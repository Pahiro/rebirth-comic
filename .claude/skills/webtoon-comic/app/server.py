#!/usr/bin/env python3
"""Comic editor: a local web app over a comic folder (the same files the skill's scripts use).

  python3 server.py path/to/repo/comic [--port 8780]

then open http://127.0.0.1:8780. Panels: drag balloons and tails, edit text and framing, see the
real lettering (letter.py renders every change), approve or send a redo to the image generator.
Sheets: approve, request, redo. Preview: the phone-width strip and the PDF. Requests to the
generator go through handoff.py (Drive via rclone), one job at a time.
"""
import argparse
import base64
import io
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

import yaml
from flask import Flask, abort, jsonify, request, send_file, send_from_directory

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))
import check_script as cs  # noqa: E402
import autoplace  # noqa: E402
import letter  # noqa: E402
import handoff  # noqa: E402

STATIC = Path(__file__).resolve().parent / "static"
app = Flask(__name__, static_folder=None)
letter.FRAMED.size = 24           # frames kept in memory: about 8 panels with their neighbours
app.json.sort_keys = False          # keep panel key order as written
COMIC: Path = None
FONTS = None
LOCK = threading.Lock()          # file writes (part yaml, refsheets, status)


# ── files ────────────────────────────────────────────────────────────────────
def part_path(part):
    return COMIC / "parts" / f"part-{part:02d}.yaml"


def load_part(part):
    return yaml.safe_load(part_path(part).read_text(encoding="utf-8"))


PARTS = letter.Cache()
PARTS.size = 4


def part_readonly(part):
    """The parsed part, kept until the file changes. Parsing takes longer than lettering a panel, so
    renders use this. Callers must not change it."""
    return PARTS.get(letter.stamp(part_path(part)), lambda: load_part(part))


def load_json(path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def ledger():
    return load_json(COMIC / "handoff.json", {"next": 1, "requests": {}})


def status_path(part):
    return COMIC / "parts" / f"part-{part:02d}.status.json"


def url(rel):
    p = COMIC / rel
    return f"/img/{rel}?t={int(p.stat().st_mtime)}" if p.exists() else None


def made_here(led, target):
    got = [r for r, q in led["requests"].items() if q.get("target") == target and q["state"] == "received"]
    return got[-1] if got else None



def rejections_path():
    """Sheets rejected in the editor, {image: {note, at}}: Claude turns each into a fixed description and a new request."""
    return COMIC / "refsheets" / "rejections.json"


def pasted_path():
    """Sheets pasted in the editor, {image: when}: approved without an Instinct request behind them."""
    return COMIC / "refsheets" / "pasted.json"

def last_request(led, target):
    got = [(r, q) for r, q in led["requests"].items() if q.get("target") == target]
    return {"id": got[-1][0], "state": got[-1][1]["state"], "reason": got[-1][1].get("reason")} if got else None


def versions_of(rel):
    """Other files that were (or could be) this image: replaced/rejected copies and A/B variants."""
    p = COMIC / rel
    stem, out = p.stem, []
    for d, label in ((p.parent / "replaced", "replaced"), (p.parent / "rejected", "rejected"), (p.parent, "variant")):
        if d.exists():
            for f in sorted(d.glob(f"{stem}.*")):
                if f != p and f.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
                    rel_f = str(f.relative_to(COMIC))
                    out.append({"file": rel_f, "url": url(rel_f), "label": label, "name": f.name})
    return out


# ── part yaml: rewrite one panel's block, keep the rest of the file (and its comments) ──
def flow(v):
    s = yaml.safe_dump(v, default_flow_style=True, width=1 << 30, allow_unicode=True, sort_keys=False)
    return s[:-5].strip() if s.endswith("\n...\n") else s.strip()


def flow_text(item):
    """A balloon as the hand-written files have it: {type: speech, text: "..."}."""
    q = lambda k, v: json.dumps(v, ensure_ascii=False) if k in ("text", "color") and isinstance(v, str) else flow(v)  # noqa: E731
    return "{" + ", ".join(f"{k}: {q(k, v)}" for k, v in item.items()) + "}"


def emit_panel(panel, comments):
    keys = ["id"] + [k for k in panel if k != "id"]
    lines = []
    for i, k in enumerate(keys):
        lead = "  - " if i == 0 else "    "
        v = panel[k]
        if k == "text" and v:
            lines.append(f"{lead}text:")
            lines += [f"      - {flow_text(t)}" for t in v]
        else:
            lines.append(f"{lead}{k}: {flow(v)}{comments.get(k, '')}")
    return lines


def panel_block(lines, pid):
    start = next((i for i, l in enumerate(lines) if re.match(rf"^  - id: {re.escape(pid)}\s*(#.*)?$", l)), None)
    if start is None:
        raise KeyError(pid)
    end = start + 1
    while end < len(lines) and not re.match(r"^(  - |  #|\S)", lines[end]):
        end += 1
    while end > start + 1 and not lines[end - 1].strip():
        end -= 1
    return start, end


def write_part(path, out):
    """Back up, then swap the new file in whole: a render may be reading it while a save runs."""
    shutil.copy(path, path.with_suffix(".yaml.bak"))
    tmp = path.with_suffix(".yaml.tmp")
    tmp.write_text(out, encoding="utf-8")
    os.replace(tmp, path)


def save_panel(part, panel):
    path = part_path(part)
    text = path.read_text(encoding="utf-8")
    lines = text.split("\n")
    start, end = panel_block(lines, panel["id"])
    comments = {}
    for l in lines[start:end]:
        m = re.match(r"^(?:  - |    )(\w+): .*?(\s{2,}#[^\"']*)$", l)
        if m:
            comments[m.group(1)] = m.group(2)
    new = lines[:start] + emit_panel(panel, comments) + lines[end:]
    out = "\n".join(new)
    back = yaml.safe_load(out)
    got = next(p for p in back["panels"] if p["id"] == panel["id"])
    if got != panel:
        raise ValueError("the edited panel didn't read back identically; nothing was saved")
    write_part(path, out)


# ── panel delete / restore / reorder: move whole panel blocks, keep comments and ids ──
# Panel ids never change, so art, status, requests and ledger keys stay attached to their panel.
def deleted_path(part):
    return COMIC / "parts" / f"part-{part:02d}.deleted.json"


def order_of(lines):
    return [p["id"] for p in (yaml.safe_load("\n".join(lines)) or {}).get("panels") or []]


def write_lines(part, lines, expect_ids):
    """Write the part file, but only if it parses and has exactly the panels expected, in that order."""
    out = "\n".join(lines)
    got = order_of(lines)
    if got != expect_ids:
        raise ValueError("the part file didn't read back as expected; nothing was saved")
    path = part_path(part)
    write_part(path, out)


def cut_block(lines, pid):
    """Remove a panel's block; returns (new lines, block lines, index it was cut at)."""
    start, end = panel_block(lines, pid)
    block = lines[start:end]
    rest = lines[:start] + lines[end:]
    # don't leave two blank lines where the panel was
    if 0 < start < len(rest) and not rest[start - 1].strip() and not rest[start].strip():
        del rest[start]
    return rest, block, start


def art_files(part, pid, folder=None):
    d = COMIC / "panels" / (folder or "")
    return [f for ext in ("png", "jpg", "jpeg", "webp") if (f := d / f"{part:02d}-{pid}.{ext}").exists()]


def delete_panel(part, pid):
    lines = part_path(part).read_text(encoding="utf-8").split("\n")
    ids = order_of(lines)
    if pid not in ids:
        raise KeyError(pid)
    i = ids.index(pid)
    rest, block, _ = cut_block(lines, pid)
    write_lines(part, rest, ids[:i] + ids[i + 1:])
    moved = []
    gone = COMIC / "panels" / "deleted"
    for f in art_files(part, pid):
        gone.mkdir(exist_ok=True)
        dest = gone / f.name
        if dest.exists():      # an older deletion of the same id: keep it, under a dated name
            dest.rename(gone / f"{f.stem}.{time.strftime('%Y%m%d-%H%M%S')}{f.suffix}")
        shutil.move(f, dest)
        moved.append(f.name)
    store = load_json(deleted_path(part), [])
    store = [d for d in store if d["id"] != pid]
    store.append({"id": pid, "after": ids[i - 1] if i else None, "before": ids[i + 1] if i + 1 < len(ids) else None,
                  "at": time.strftime("%Y-%m-%d %H:%M:%S"), "art": moved, "lines": block})
    deleted_path(part).write_text(json.dumps(store, indent=1, ensure_ascii=False), encoding="utf-8")


def restore_panel(part, pid):
    store = load_json(deleted_path(part), [])
    entry = next((d for d in store if d["id"] == pid), None)
    if not entry:
        raise KeyError(pid)
    lines = part_path(part).read_text(encoding="utf-8").split("\n")
    ids = order_of(lines)
    if pid in ids:
        raise ValueError(f"part {part} already has a panel {pid}")
    block = entry["lines"]
    # back where it was: after its old predecessor, else before its old successor, else at the end
    if entry.get("after") in ids:
        at = panel_block(lines, entry["after"])[1]
        new_ids = ids[:ids.index(entry["after"]) + 1] + [pid] + ids[ids.index(entry["after"]) + 1:]
    elif entry.get("before") in ids:
        at = panel_block(lines, entry["before"])[0]
        new_ids = ids[:ids.index(entry["before"])] + [pid] + ids[ids.index(entry["before"]):]
    elif ids:
        at = panel_block(lines, ids[-1])[1]
        new_ids = ids + [pid]
    else:
        raise ValueError("the part has no panels to put it next to")
    write_lines(part, lines[:at] + block + lines[at:], new_ids)
    for name in entry.get("art") or []:
        src, dest = COMIC / "panels" / "deleted" / name, COMIC / "panels" / name
        if src.exists() and not dest.exists():
            shutil.move(src, dest)
    deleted_path(part).write_text(json.dumps([d for d in store if d["id"] != pid], indent=1, ensure_ascii=False),
                                  encoding="utf-8")


def move_panel(part, pid, d):
    lines = part_path(part).read_text(encoding="utf-8").split("\n")
    ids = order_of(lines)
    i = ids.index(pid)
    j = i + d
    if not 0 <= j < len(ids):
        raise ValueError("already at the end")
    new_ids = list(ids)
    new_ids[i], new_ids[j] = new_ids[j], new_ids[i]
    rest, block, _ = cut_block(lines, pid)
    if d < 0:
        at = panel_block(rest, ids[j])[0]
    else:
        at = panel_block(rest, ids[j])[1]
    write_lines(part, rest[:at] + block + rest[at:], new_ids)


def move_text(part, src_id, dst_id, indexes):
    """Move balloons from one panel to another. Dragged pins and tail aims belong to the old
    panel's picture, so they're dropped. Moving forward puts them first, moving back puts them last."""
    script = load_part(part)
    ids = [p["id"] for p in script["panels"]]
    src = next(p for p in script["panels"] if p["id"] == src_id)
    dst = next(p for p in script["panels"] if p["id"] == dst_id)
    texts = src.get("text") or []
    indexes = sorted(set(indexes))
    if not indexes or any(not 0 <= k < len(texts) for k in indexes):
        raise ValueError("no such balloon")
    moving = [texts[k] for k in indexes]
    for t in moving:
        t.pop("at", None)
        t.pop("to", None)
    src["text"] = [t for k, t in enumerate(texts) if k not in indexes]
    if not src["text"]:
        del src["text"]
    forward = ids.index(dst_id) > ids.index(src_id)
    dst["text"] = moving + (dst.get("text") or []) if forward else (dst.get("text") or []) + moving
    save_panel(part, src)
    save_panel(part, dst)
    return len(moving)


# ── rendering ───────────────────────────────────────────────────────────────
def fonts():
    global FONTS
    if FONTS is None:
        FONTS = letter.make_fonts()
    return FONTS


CONTEXT = 420      # px of the neighbouring panels shown above and below the edited one


def clear_overlay(strip, panel, part, rect):
    """Tint what automatic placement keeps clear: red faces / hand-drawn boxes, amber hands, blue figures."""
    from PIL import Image as _I
    art_path = letter.find_art(COMIC, part, panel)
    if not art_path:
        return
    with _I.open(art_path) as art:
        size = art.size
    info = autoplace.PanelInfo(COMIC, str(art_path), size, rect, panel.get("focus", (0.5, 0.5)), panel.get("clear"),
                               mirror=bool(panel.get("mirror")), zoom=panel.get("zoom", 1))
    x0, y0, x1, y1 = (int(v) for v in rect)
    over = _I.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
    px, step = over.load(), 4
    for yy in range(0, y1 - y0, step):
        for xx in range(0, x1 - x0, step):
            w = info.weight(x0 + xx, y0 + yy)
            c = (255, 40, 40, 110) if w > 0.9 else (255, 190, 0, 110) if w > 0.6 else (60, 140, 255, 90) if w > 0.2 else None
            if c:
                for dy in range(step):
                    for dx in range(step):
                        if xx + dx < over.width and yy + dy < over.height:
                            px[xx + dx, yy + dy] = c
    base = strip.crop((x0, y0, x1, y1)).convert("RGBA")
    base.alpha_composite(over)
    strip.paste(base.convert(strip.mode), (x0, y0))


def render_panel(part, panel, clear=False):
    """Render the edited panel between its neighbours, as it sits in the strip, so overlaps with
    the next panel (or an inset pulled up over the previous one) show while editing. Only the
    edited panel's balloons are editable; the neighbours' come back as 'ghosts' for collision checks."""
    auto_place = False
    try:
        script = part_readonly(part)
        auto_place = bool(script.get("auto_place", True))
        panels = [p for p in script.get("panels") or [] if not p.get("skip")]
        i = next(n for n, p in enumerate(panels) if p["id"] == panel["id"])
        context = panels[max(0, i - 1):i] + [dict(panel, skip=False)] + panels[i + 1:i + 2]
        # an inset's side alternates through the whole part, so pin the sides it really gets
        sides = letter.inset_sides(panels[:i] + [dict(panel, skip=False)] + panels[i + 1:])
        context = [dict(p, align=sides[p["id"]]) if p["id"] in sides else p for p in context]
    except (StopIteration, OSError, TypeError):
        context = [dict(panel, skip=False)]
    strip, placed, items, height, notes = letter.render(COMIC, part, {"panels": context, "auto_place": auto_place}, fonts())
    y, img, x = next((p for p in placed if getattr(p[1], "pid", None) == panel["id"]), placed[0])
    if clear:
        clear_overlay(strip, panel, part, (x, y, x + img.width, y + img.height))
    top = max(0, int(y) - CONTEXT)
    bottom = min(strip.height, int(y + img.height) + CONTEXT)
    for it in items:      # balloons of this panel may reach past the crop: keep them in view
        if getattr(it, "owner", None) == panel["id"]:
            top = min(top, max(0, int(it.rect[1]) - 20))
            bottom = max(bottom, min(strip.height, int(it.rect[3]) + 20))
    strip = strip.crop((0, top, strip.width, bottom))
    shift = lambda r: [r[0], r[1] - top, r[2], r[3] - top]
    rect = shift([x, y, x + img.width, y + img.height])
    texts = panel.get("text") or []
    out, ghosts = [], []
    for it in items:
        i = next((n for n, t in enumerate(texts) if t is it.spec), None)
        if i is not None:
            out.append({"i": i, "kind": it.kind, "rect": shift(it.rect), "tw": it.tw, "base": it.base,
                        "target": [it.target[0], it.target[1] - top] if it.target else None,
                        "outside": not it.spec.get("at") and it.pos.startswith(("above", "below"))})
        elif it.kind != "sfx":
            ghosts.append({"rect": shift(it.rect), "owner": getattr(it, "owner", None)})
    pid = panel["id"]
    notes = [n for n in notes if n.startswith((f"{pid}:", f"{pid}/")) or f"/{pid}:" in n]
    buf = io.BytesIO()
    strip.save(buf, "JPEG", quality=88)
    return {"image": "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode(),
            "w": strip.width, "h": strip.height, "rect": rect, "items": out, "ghosts": ghosts,
            "margin": letter.MARGIN, "notes": notes}


# ── jobs: handoff.py runs, one at a time ─────────────────────────────────────
JOBS, JOBQ = [], queue.Queue()


def worker():
    while True:
        job = JOBQ.get()
        job["state"] = "running"
        job["started"] = time.time()
        try:
            r = subprocess.run(job["cmd"], capture_output=True, text=True, cwd=COMIC)
            log = [l for l in (r.stdout + r.stderr).splitlines() if "client_id" not in l]
            job["log"] = "\n".join(log)
            job["message"] = next((l[9:] for l in log if l.startswith("MESSAGE: ")), "")
            job["state"] = "done" if r.returncode == 0 else "failed"
        except Exception as e:     # noqa: BLE001
            job["log"], job["state"] = str(e), "failed"
        job["finished"] = time.time()


def enqueue(title, args, script="handoff.py"):
    job = {"id": len(JOBS) + 1, "title": title, "state": "queued", "log": "", "message": "",
           "cmd": [sys.executable, str(SCRIPTS / script), str(COMIC), *map(str, args)]}
    JOBS.append(job)
    JOBQ.put(job)
    return job


def public(job):
    return {k: v for k, v in job.items() if k != "cmd"}


# ── routes ──────────────────────────────────────────────────────────────────
@app.get("/")
def index():
    return send_from_directory(STATIC, "index.html")


@app.get("/static/<path:name>")
def static_file(name):
    return send_from_directory(STATIC, name)


@app.get("/img/<path:rel>")
def img(rel):
    p = (COMIC / rel).resolve()
    if COMIC.resolve() not in p.parents or not p.is_file():
        abort(404)
    r = send_file(p)
    r.headers["Cache-Control"] = "no-store"
    return r


@app.get("/api/parts")
def parts():
    nums = sorted(int(m.group(1)) for f in (COMIC / "parts").glob("part-*.yaml")
                  if (m := re.match(r"part-(\d+)\.yaml$", f.name)))
    return jsonify({"parts": nums, "comic": COMIC.name})


def needs_review(status, art, instinct):
    """New art nobody has judged: Instinct art with no verdict yet, or art newer than its verdict."""
    if not art or not art.exists():
        return False
    if not status.get("state"):
        return instinct
    at = status.get("at")
    if not at:
        return False
    try:
        t = time.mktime(time.strptime(at, "%Y-%m-%d %H:%M:%S"))
    except ValueError:      # older entries have minutes only: count them as the end of that minute
        t = time.mktime(time.strptime(at, "%Y-%m-%d %H:%M")) + 59
    return art.stat().st_mtime > t + 1


@app.get("/api/state/<int:part>")
def state(part):
    script = load_part(part)
    led = ledger()
    st = load_json(status_path(part), {})
    bible = cs.load(COMIC / "bible.yaml")
    panels = []
    for p in script.get("panels") or []:
        rel = f"panels/{part:02d}-{p['id']}.png"
        art = letter.find_art(COMIC, part, p)
        rel = str(art.relative_to(COMIC)) if art else rel
        inst = bool(made_here(led, rel))
        vers = versions_of(rel)
        review = needs_review(st.get(p["id"], {}), art, inst)
        panels.append({"panel": p, "image": url(rel) if art else None, "file": rel,
                       "instinct": inst, "request": last_request(led, rel),
                       "status": st.get(p["id"], {}), "review": review,
                       # a redraw arrived and the art it replaced is kept: a new alternative to compare
                       "new_alt": bool(review and any(v["label"] == "replaced" for v in vers)),
                       "versions": vers})
    manifest = cs.load(COMIC / "refsheets.yaml") if (COMIC / "refsheets.yaml").exists() else {}
    sheets = []
    pasted = load_json(pasted_path(), {})
    rejected = load_json(rejections_path(), {})
    for key, vs in manifest.items():
        for v in vs:
            sheets.append({"key": key, "version": v["version"], "image": v["image"], "url": url(v["image"]),
                           "approved": bool(v.get("approved")), "first_needed": v.get("first_needed"),
                           "instinct": bool(made_here(led, v["image"])), "request": last_request(led, v["image"]),
                           "pasted": v["image"] in pasted, "rejected": rejected.get(v["image"]),
                           "look": v.get("look"), "versions": versions_of(v["image"])})
    reqs = [dict(q, id=r) for r, q in led["requests"].items()]
    return jsonify({"panels": panels, "sheets": sheets, "requests": reqs,
                    "message": handoff.message(led, handoff.handoff_folder(COMIC)),
                    "characters": sorted((bible.get("characters") or {}).keys()),
                    "frames": list(letter.FRAMES), "gaps": list(letter.GAPS),
                    "auto_place": bool(script.get("auto_place", True)),
                    "deleted": [{"id": d["id"], "after": d.get("after"), "at": d.get("at"),
                                 "image": url(f"panels/deleted/{d['art'][0]}") if d.get("art") else None,
                                 "summary": deleted_summary(d)}
                                for d in reversed(load_json(deleted_path(part), []))],
                    "jobs": [public(j) for j in JOBS]})


def deleted_summary(d):
    try:
        p = yaml.safe_load("panels:\n" + "\n".join(d["lines"]))["panels"][0]
    except Exception:      # noqa: BLE001
        return ""
    words = " / ".join(t.get("text", "") for t in p.get("text") or [])
    return f"{p.get('shot', '')}: {words or p.get('action', '')}"


def panel_op(part, fn, *args):
    with LOCK:
        try:
            out = fn(part, *args)
        except (KeyError, ValueError, StopIteration) as e:
            return jsonify({"error": str(e) or "no such panel"}), 400
    return jsonify({"ok": True, "result": out})


@app.post("/api/panel-delete/<int:part>/<pid>")
def api_delete_panel(part, pid):
    return panel_op(part, delete_panel, pid)


@app.post("/api/panel-restore/<int:part>/<pid>")
def api_restore_panel(part, pid):
    return panel_op(part, restore_panel, pid)


@app.post("/api/panel-move/<int:part>/<pid>")
def api_move_panel(part, pid):
    return panel_op(part, move_panel, pid, -1 if request.get_json().get("dir", 1) < 0 else 1)


@app.post("/api/text-move/<int:part>")
def api_move_text(part):
    b = request.get_json()
    return panel_op(part, move_text, b["from"], b["to"], b["indexes"])


@app.post("/api/render/<int:part>/<pid>")
def render_one(part, pid):
    panel = request.get_json()
    try:
        return jsonify(render_panel(part, panel, clear=request.args.get("clear") == "1"))
    except SystemExit as e:        # letter.py exits on a bad frame name etc.
        return jsonify({"error": str(e)}), 400
    except Exception as e:         # noqa: BLE001
        return jsonify({"error": f"{type(e).__name__}: {e}"}), 400


@app.post("/api/panel/<int:part>/<pid>")
def save(part, pid):
    panel = request.get_json()
    if panel.get("id") != pid:
        return jsonify({"error": "panel id mismatch"}), 400
    with LOCK:
        try:
            save_panel(part, panel)
        except Exception as e:     # noqa: BLE001
            return jsonify({"error": str(e)}), 400
    return jsonify({"ok": True})


@app.get("/api/check/<int:part>")
def check_part(part):
    """Script check for the panels in ?ids=p01,p02. It takes a second or two of solid CPU, so it runs
    in its own process: in a thread it would hold up the renders."""
    code = ("import json, sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); import check_script as cs\n"
            "try: e, w, _ = cs.check(Path(sys.argv[2]), int(sys.argv[3]))\n"
            "except SystemExit as x: e, w = [str(x)], []\n"
            "print(json.dumps([e, w]))")
    r = subprocess.run([sys.executable, "-c", code, str(SCRIPTS), str(COMIC), str(part)], capture_output=True, text=True)
    if r.returncode:
        return jsonify({"error": (r.stderr.strip().splitlines() or ["the check failed"])[-1]}), 500
    errors, warns = json.loads(r.stdout.strip().splitlines()[-1])
    ids = [re.escape(i) for i in request.args.get("ids", "").split(",") if i]
    mine = lambda xs: [x for x in xs if ids and re.search(rf"\b({'|'.join(ids)})\b", x)]   # noqa: E731
    return jsonify({"errors": mine(errors), "warnings": mine(warns)})


@app.post("/api/status/<int:part>/<pid>")
def set_status(part, pid):
    body = request.get_json()
    with LOCK:
        st = load_json(status_path(part), {})
        if body.get("state"):
            st[pid] = {"state": body["state"], "note": body.get("note", ""), "at": time.strftime("%Y-%m-%d %H:%M:%S")}
        else:
            st.pop(pid, None)
        status_path(part).write_text(json.dumps(st, indent=1, ensure_ascii=False), encoding="utf-8")
    return jsonify({"ok": True})


@app.post("/api/status-bulk/<int:part>")
def set_status_bulk(part):
    """One verdict for many panels at once (the panel list's "Approve all")."""
    body = request.get_json()
    now = time.strftime("%Y-%m-%d %H:%M:%S")
    with LOCK:
        st = load_json(status_path(part), {})
        for pid in body.get("ids") or []:
            st[pid] = {"state": body.get("state", "approved"), "note": "", "at": now}
        status_path(part).write_text(json.dumps(st, indent=1, ensure_ascii=False), encoding="utf-8")
    return jsonify({"ok": True, "count": len(body.get("ids") or [])})


@app.post("/api/sheet/approve")
def approve_sheet():
    body = request.get_json()
    with LOCK:
        manifest = cs.load(COMIC / "refsheets.yaml")
        hit = [v for vs in manifest.values() for v in vs if v["image"] == body["image"]]
        if not hit:
            return jsonify({"error": "no such sheet"}), 404
        if body["approved"] and not (COMIC / body["image"]).exists():
            return jsonify({"error": "there's no image to approve yet"}), 400
        for v in hit:
            v["approved"] = bool(body["approved"])
        (COMIC / "refsheets.yaml").write_text(yaml.safe_dump(manifest, sort_keys=False), encoding="utf-8")
        if body["approved"]:
            clear_rejection(body["image"])
    return jsonify({"ok": True})


def clear_rejection(image):
    rj = load_json(rejections_path(), {})
    if rj.pop(image, None) is not None:
        rejections_path().write_text(json.dumps(rj, indent=1, ensure_ascii=False), encoding="utf-8")


@app.post("/api/sheet/reject")
def reject_sheet():
    """Unapprove a sheet and keep the reason for Claude (scripts/rejections.py lists them)."""
    body = request.get_json() or {}
    note = (body.get("note") or "").strip()
    if not note:
        return jsonify({"error": "say what is wrong"}), 400
    with LOCK:
        manifest = cs.load(COMIC / "refsheets.yaml")
        hit = [v for vs in manifest.values() for v in vs if v["image"] == body.get("image")]
        if not hit:
            return jsonify({"error": "no such sheet"}), 404
        for v in hit:
            v["approved"] = False
        (COMIC / "refsheets.yaml").write_text(yaml.safe_dump(manifest, sort_keys=False), encoding="utf-8")
        rj = load_json(rejections_path(), {})
        rj[body["image"]] = {"note": note, "at": time.strftime("%Y-%m-%d %H:%M:%S")}
        rejections_path().write_text(json.dumps(rj, indent=1, ensure_ascii=False), encoding="utf-8")
    return jsonify({"ok": True})


@app.post("/api/restore")
def restore():
    """Make an older version the current image; the current one moves to replaced/."""
    body = request.get_json()
    target, src = (COMIC / body["target"]).resolve(), (COMIC / body["file"]).resolve()
    root = COMIC.resolve()
    if root not in target.parents or root not in src.parents or not src.is_file():
        return jsonify({"error": "bad path"}), 400
    with LOCK:
        if target.exists():
            old = target.parent / "replaced"
            old.mkdir(exist_ok=True)
            shutil.move(target, old / f"{target.stem}.before-restore-{time.strftime('%Y%m%d-%H%M%S')}{target.suffix}")
        shutil.copy(src, target)
    return jsonify({"ok": True})


@app.post("/api/panel-image/<int:part>/<pid>")
def paste_panel_image(part, pid):
    """A fixed panel drawn elsewhere (Gemini, ChatGPT, a paint-over): pasted or dropped in the editor.
    Scaled and centre-cropped to the current art's size, saved as panels/NN-pid.png; the old art moves to
    replaced/; a request still waiting for that panel is cancelled; the panel is marked approved."""
    from PIL import Image
    script = load_part(part)
    panel = next((p for p in script.get("panels") or [] if p["id"] == pid), None)
    if not panel:
        return jsonify({"error": f"no panel {pid} in part {part}"}), 404
    data = (request.get_json() or {}).get("data", "")
    try:
        img = Image.open(io.BytesIO(base64.b64decode(data.split(",", 1)[-1]))).convert("RGB")
    except Exception:      # noqa: BLE001
        return jsonify({"error": "that isn't an image I can read"}), 400
    target = COMIC / "panels" / f"{part:02d}-{pid}.png"
    rel = str(target.relative_to(COMIC))
    with LOCK:
        old = letter.find_art(COMIC, part, panel)
        size = Image.open(old).size if old else img.size
        r = max(size[0] / img.width, size[1] / img.height)
        img = img.resize((max(size[0], round(img.width * r)), max(size[1], round(img.height * r))), Image.LANCZOS)
        left, top = (img.width - size[0]) // 2, (img.height - size[1]) // 2
        img = img.crop((left, top, left + size[0], top + size[1]))
        stamp = time.strftime("%Y%m%d-%H%M%S")
        for f in art_files(part, pid):
            (f.parent / "replaced").mkdir(exist_ok=True)
            shutil.move(f, f.parent / "replaced" / f"{f.stem}.before-paste-{stamp}{f.suffix}")
        img.save(target)
        st = load_json(status_path(part), {})
        st[pid] = {"state": "approved", "note": "fixed art pasted in the editor",
                   "at": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(time.time() + 2))}
        status_path(part).write_text(json.dumps(st, indent=1, ensure_ascii=False), encoding="utf-8")
    req = last_request(ledger(), rel)
    job = None
    if req and req["state"] == "requested":
        job = public(enqueue(f"Cancel {req['id']} (part {part} {pid}: fixed art pasted)", [part, "cancel", "--only", req["id"]]))
    return jsonify({"ok": True, "size": list(size), "cancelled": req["id"] if job else None, "job": job})



@app.post("/api/sheet-image")
def paste_sheet_image():
    """A fixed reference sheet drawn elsewhere (Gemini, ChatGPT, a paint-over): pasted or dropped on its card.
    Saved at the sheet's own path as drawn (no crop: a sheet's views run to its edges); the old file moves to
    replaced/; a request still waiting for it is cancelled; the version is marked approved."""
    from PIL import Image
    body = request.get_json() or {}
    rel = body.get("image", "")
    try:
        img = Image.open(io.BytesIO(base64.b64decode(body.get("data", "").split(",", 1)[-1])))
        img = img.convert("RGBA" if img.mode in ("RGBA", "LA", "P") else "RGB")
    except Exception:      # noqa: BLE001
        return jsonify({"error": "that isn't an image I can read"}), 400
    with LOCK:
        manifest = cs.load(COMIC / "refsheets.yaml")
        hit = [v for vs in manifest.values() for v in vs if v["image"] == rel]
        if not hit:
            return jsonify({"error": "no such sheet"}), 404
        target = COMIC / rel
        stamp = time.strftime("%Y%m%d-%H%M%S")
        for ext in ("png", "jpg", "jpeg", "webp"):
            f = target.with_suffix("." + ext)
            if f.exists():
                (f.parent / "replaced").mkdir(exist_ok=True)
                shutil.move(f, f.parent / "replaced" / f"{f.stem}.before-paste-{stamp}{f.suffix}")
        target.parent.mkdir(parents=True, exist_ok=True)
        img.save(target)
        for v in hit:
            v["approved"] = True
        (COMIC / "refsheets.yaml").write_text(yaml.safe_dump(manifest, sort_keys=False), encoding="utf-8")
        pasted = load_json(pasted_path(), {})
        pasted[rel] = time.strftime("%Y-%m-%d %H:%M:%S")
        pasted_path().write_text(json.dumps(pasted, indent=1), encoding="utf-8")
        clear_rejection(rel)
    req = last_request(ledger(), rel)
    job = None
    if req and req["state"] == "requested":
        job = public(enqueue(f"Cancel {req['id']} (sheet {target.stem}: fixed art pasted)",
                             [int(body.get("part") or 1), "cancel", "--only", req["id"]]))
    return jsonify({"ok": True, "size": list(img.size), "cancelled": req["id"] if job else None, "job": job})


@app.get("/api/overview")
def overview():
    """Per part: panels waiting for Instinct, redraws that failed, and new versions not yet reviewed."""
    led = ledger()
    last = {}
    for r, q in led["requests"].items():
        if q.get("kind") == "panel" and q.get("state") != "cancelled":
            last[q.get("target")] = (r, q)
    out = {}
    for f in (COMIC / "parts").glob("part-*.yaml"):
        m = re.match(r"part-(\d+)\.yaml$", f.name)
        if not m:
            continue
        n = int(m.group(1))
        st = load_json(status_path(n), {})
        c = {"waiting": 0, "failed": 0, "new": 0, "review": 0, "rejected": 0}
        for pid, s_ in st.items():
            q = last.get(f"panels/{n:02d}-{pid}.png", (None, {}))[1]
            if s_.get("state") == "rejected" and q.get("state") != "requested" \
                    and not needs_review(s_, COMIC / f"panels/{n:02d}-{pid}.png", True):
                c["rejected"] += 1
        for target, (r, q) in last.items():
            if not str(target).startswith(f"panels/{n:02d}-"):
                continue
            pid = Path(target).stem.split("-", 1)[1]
            if q["state"] == "requested":
                c["waiting"] += 1
            elif q["state"] == "failed":
                c["failed"] += 1
            elif q["state"] == "received" and needs_review(st.get(pid, {}), COMIC / target, True):
                c["review"] += 1
                if any((COMIC / "panels" / "replaced").glob(f"{Path(target).stem}.*")):
                    c["new"] += 1
        out[n] = c
    return jsonify(out)


@app.post("/api/request")
def make_request():
    """Ask the generator for a sheet or panel (a redo when there's a change note)."""
    b = request.get_json()
    part, change = int(b["part"]), (b.get("change") or "").strip()
    if b["kind"] == "sheet":
        args = [part, "sheets", "--image", b["target"]]
        title = f"{'Redo' if change else 'Request'} sheet {Path(b['target']).stem}"
    else:
        args = [part, "panels", "--only", b["target"]]
        title = f"{'Redo' if change else 'Request'} panel {b['target']}"
    if change:
        args += ["--change", change]
    if b["kind"] == "panel" and not b.get("keep_prev"):
        args += ["--fresh"]   # the previous attempt anchors its own mistakes (rebirth 6/p70, p102)
    return jsonify(public(enqueue(title, args)))


@app.post("/api/pull")
def pull():
    return jsonify(public(enqueue("Pull results from Drive", [int(request.get_json()["part"]), "pull"])))


@app.post("/api/publish")
def publish_site():
    """Rebuild the reader site from the lettered parts and deploy it.
    Target comes from site.deploy (or top-level deploy) in bible.yaml, or COMIC_DEPLOY_TARGET."""
    b = cs.load(COMIC / "bible.yaml") or {}
    target = os.environ.get("COMIC_DEPLOY_TARGET") or (b.get("site") or {}).get("deploy") or b.get("deploy")
    args = ["--deploy", str(target)] if target else []
    title = f"Publish site → {target}" if target else "Publish site (build only: no deploy target in bible.yaml)"
    return jsonify(public(enqueue(title, args, script="publish.py")))


@app.get("/api/jobs")
def jobs():
    return jsonify([public(j) for j in JOBS])


@app.post("/api/render/<int:part>")
def render_part(part):
    b = request.get_json() or {}
    script = load_part(part)
    try:
        strip, placed, items, height, notes = letter.render(COMIC, part, script, fonts())
    except SystemExit as e:
        return jsonify({"error": str(e)}), 400
    out = COMIC / "out" / f"part-{part:02d}"
    pdf = out / f"part-{part:02d}.pdf" if b.get("pdf") else None
    front = letter.cover_page(800, fonts(), b.get("title") or script.get("title") or (cs.load(COMIC / "bible.yaml") or {}).get("title") or "Comic", f"Part {part}",
                              b.get("credit") or script.get("credit")) if pdf or b.get("png") else None
    long_png = out / f"part-{part:02d}.png" if b.get("png") else None
    n, _ = letter.write_outputs(strip, placed, items, height, out, 1280, pdf, front, long_png)
    rel = f"out/part-{part:02d}"
    return jsonify({"slices": [url(f"{rel}/slice-{i:02d}.jpg") for i in range(1, n + 1)],
                    "pdf": url(f"{rel}/part-{part:02d}.pdf") if pdf else None,
                    "png": url(f"{rel}/part-{part:02d}.png") if long_png else None,
                    "pdf_path": str(pdf) if pdf else None,
                    "png_path": str(long_png) if long_png else None, "notes": notes})


def main():
    global COMIC
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("comic_dir", type=Path)
    ap.add_argument("--port", type=int, default=8780)
    ap.add_argument("--host", default="127.0.0.1",
                    help="bind address; 0.0.0.0 for LAN/tailnet access, or a Tailscale IP for tailnet-only")
    a = ap.parse_args()
    COMIC = a.comic_dir.expanduser().resolve()
    threading.Thread(target=worker, daemon=True).start()
    shown = "127.0.0.1" if a.host == "127.0.0.1" else a.host
    print(f"Comic editor for {COMIC} on http://{shown}:{a.port}")
    app.run(host=a.host, port=a.port, threaded=True)


if __name__ == "__main__":
    main()
