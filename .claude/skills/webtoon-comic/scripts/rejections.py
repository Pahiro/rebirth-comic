#!/usr/bin/env python3
"""List what Bennet rejected in the editor, with the reason and what the script says now, so Claude can
turn each one into a fix (script, ledger, bible, sheet) and a new request.

    rejections.py COMIC [PART ...]      # every open rejection (all parts when none given)
    rejections.py COMIC 22 --json

A panel rejection is open while its status is `rejected`, no request for it is waiting, and no newer art
has come back. A sheet rejection lives in refsheets/rejections.json until the sheet is approved or replaced.

Fixing one: edit the panel (or bible/ledger), run check_script.py COMIC PART, then
    handoff.py COMIC PART panels --only pXX --fresh --change "<what must be different>"
(--fresh unless the old picture is a good base and only a detail is wrong), and for a sheet: move the
rejected file to refsheets/rejected/, check_script.py --write, handoff.py COMIC PART sheets --image <image>.
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_script import scenes_in_force  # noqa: E402


def load_json(p, default):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def ts(s):
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return time.mktime(time.strptime(s, fmt))
        except (TypeError, ValueError):
            pass
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("comic", type=Path)
    ap.add_argument("parts", nargs="*", type=int)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    comic = a.comic.expanduser().resolve()
    led = load_json(comic / "handoff.json", {"requests": {}})["requests"]
    last = {}
    for rid, q in led.items():
        if q.get("state") != "cancelled":
            last[q.get("target")] = (rid, q)

    parts = a.parts or sorted(int(m.group(1)) for f in (comic / "parts").glob("part-*.status.json")
                              if (m := re.match(r"part-(\d+)\.status\.json$", f.name)))
    out = {"panels": [], "sheets": []}
    for n in parts:
        st = load_json(comic / "parts" / f"part-{n:02d}.status.json", {})
        script = yaml.safe_load((comic / "parts" / f"part-{n:02d}.yaml").read_text(encoding="utf-8"))
        panels = {p["id"]: p for p in script.get("panels") or []}
        scenes = scenes_in_force(script.get("panels"))
        for pid, s in st.items():
            if s.get("state") != "rejected":
                continue
            art = next((f for e in ("png", "jpg", "jpeg", "webp") if (f := comic / "panels" / f"{n:02d}-{pid}.{e}").exists()), None)
            rid, q = last.get(f"panels/{n:02d}-{pid}.png", (None, {}))
            if q.get("state") == "requested":
                continue            # already re-requested
            if art and art.stat().st_mtime > ts(s.get("at")) + 1:
                continue            # newer art came back: it's up for review again
            p = {**panels.get(pid, {}), "scene": scenes.get(pid) or "(none set)"}
            out["panels"].append({
                "part": n, "id": pid, "reason": s.get("note", ""), "at": s.get("at"),
                "image": str(art.relative_to(comic)) if art else None, "last_request": rid,
                "panel": {k: p[k] for k in ("scene", "frame", "location", "characters", "pose", "facing", "blocking", "extras",
                                            "camera", "positions", "shot", "action", "lighting", "props", "style_ref")
                          if k in p}})

    for image, r in load_json(comic / "refsheets" / "rejections.json", {}).items():
        rid, q = last.get(image, (None, {}))
        out["sheets"].append({"image": image, "reason": r.get("note", ""), "at": r.get("at"),
                              "last_request": rid, "waiting": q.get("state") == "requested"})

    if a.json:
        print(json.dumps(out, indent=1, ensure_ascii=False, default=str))
        return
    for s in out["sheets"]:
        print(f"SHEET  {s['image']}  ({s['at']}{', new request waiting' if s['waiting'] else ''})\n  reason: {s['reason']}\n")
    for p in out["panels"]:
        print(f"PANEL  {p['part']}/{p['id']}  {p['image'] or '(no art)'}  last {p['last_request']}  ({p['at']})")
        print(f"  reason: {p['reason']}")
        for k, v in p["panel"].items():
            print(f"  {k}: {v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)}")
        print()
    print(f"{len(out['panels'])} panel(s), {len(out['sheets'])} sheet(s) rejected")


if __name__ == "__main__":
    main()
