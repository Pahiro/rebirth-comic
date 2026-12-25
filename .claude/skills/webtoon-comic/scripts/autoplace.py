"""Automatic balloon placement: put each balloon where it covers the least that matters.

letter.py calls place() for every balloon that isn't pinned (no at:) and has no fixed pos (pos left
out, or pos: auto; letter.py --auto treats every unpinned balloon that way). The panel's keep-clear
map from keepclear.py (panels/clear/NN-pXX.png + .json) says what matters: faces most, then hands,
then the figures. Without a map the panel counts as free and placement falls back to reading order.

Each balloon tries a grid of centres inside the panel, straddling its frame and spilling into the
gutter or margins, and scores each:
  cover    what it hides: face 1.0, hand 0.45, figure 0.1 per sample point; other panels' art 0.35;
           blank gutter 0.04 (outside the frame is allowed, just slightly worse than empty art)
  tail     the distance to the speaker's face, so balloons stay near whoever talks; sitting nearer
           another face than the speaker's costs extra (it would read as theirs), and so does a tail
           that would run through another balloon
  order    a little for sitting lower; hard rule: below the previous balloon and overlapping nothing
The cheapest wins. The tail then aims at the speaker's mouth (the face matched to the speaker by the
panel's blocking: "the old knight stands on the left").
A panel's `clear:` list adds hand-drawn boxes on top of the map (drawn in the editor's Keep clear
view): {box: [x0, y0, x1, y1] as fractions of the frame, weight: face | free}.
"""
import json
import math
import re
from pathlib import Path

from PIL import Image

COVER_W, OTHER_ART, GUTTER = 10.0, 0.35, 0.04
TAIL_W, ORDER_W, WRONG_FACE, TAIL_CROSS = 6.0, 0.35, 2.0, 3.0


class PanelInfo:
    """Keep-clear data for one placed panel: maps strip coordinates to the art's weight map."""

    def __init__(self, comic, art_path, art_size, rect, focus, boxes=None, mirror=False, zoom=1.0):
        self.rect = rect
        self.wmap = self.faces = None
        # hand-drawn boxes from the panel's clear: list, as fractions of the frame; weight face | free
        self.boxes = [(b["box"], 1.0 if b.get("weight", "face") == "face" else 0.0) for b in boxes or []
                      if isinstance(b, dict) and len(b.get("box", [])) == 4]
        if not art_path:
            return
        base = Path(comic) / "panels" / "clear" / Path(art_path).stem
        if not (base.with_suffix(".png").exists() and base.with_suffix(".json").exists()):
            return
        self.wmap = Image.open(base.with_suffix(".png")).convert("L")
        info = json.loads(base.with_suffix(".json").read_text())
        if mirror:   # the art is drawn flipped, so flip what must stay clear with it
            self.wmap = self.wmap.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            for k in ("faces", "hands", "people"):
                info[k] = [[1 - b[2], b[1], 1 - b[0], b[3], *b[4:]] for b in info.get(k, [])]
        self.px, self.msize = self.wmap.load(), self.wmap.size
        # the crop letter.cover() takes of the art, as fractions of the image
        W, H = art_size
        w, h = rect[2] - rect[0], rect[3] - rect[1]
        scale = max(w / W, h / H) * max(1.0, float(zoom or 1))
        cw, ch = w / scale, h / scale
        fx, fy = focus
        x0 = min(max(fx * W - cw / 2, 0), W - cw)
        y0 = min(max(fy * H - ch / 2, 0), H - ch)
        self.crop = (x0 / W, y0 / H, cw / W, ch / H)
        self.faces = [f for f in info.get("faces", []) if self._visible(f)]

    def _visible(self, box):
        cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        x0, y0, cw, ch = self.crop
        return x0 <= cx <= x0 + cw and y0 <= cy <= y0 + ch

    def to_strip(self, u, v):
        x0, y0, cw, ch = self.crop
        r = self.rect
        return r[0] + (u - x0) / cw * (r[2] - r[0]), r[1] + (v - y0) / ch * (r[3] - r[1])

    def weight(self, sx, sy):
        """0..1 at a strip point inside this panel."""
        r = self.rect
        if self.boxes:
            fx, fy = (sx - r[0]) / (r[2] - r[0]), (sy - r[1]) / (r[3] - r[1])
            for (x0, y0, x1, y1), w in reversed(self.boxes):     # the last drawn box wins
                if x0 <= fx <= x1 and y0 <= fy <= y1:
                    return w
        if self.wmap is None:
            return 0.0
        x0, y0, cw, ch = self.crop
        u = x0 + (sx - r[0]) / (r[2] - r[0]) * cw
        v = y0 + (sy - r[1]) / (r[3] - r[1]) * ch
        mw, mh = self.msize
        mx = min(mw - 1, max(0, int(u * mw)))
        my = min(mh - 1, max(0, int(v * mh)))
        return self.px[mx, my] / 255


def inside(r, x, y):
    return r[0] <= x <= r[2] and r[1] <= y <= r[3]


def samples(cx, cy, rx, ry, n=7):
    """Points spread over the balloon's ellipse."""
    pts = []
    for i in range(n):
        for j in range(n):
            u, v = (i + 0.5) / n * 2 - 1, (j + 0.5) / n * 2 - 1
            if u * u + v * v <= 1:
                pts.append((cx + u * rx, cy + v * ry))
    return pts


def coverage(cx, cy, rx, ry, info, others):
    pts = samples(cx, cy, rx, ry)
    cost = 0.0
    for x, y in pts:
        if inside(info.rect, x, y):
            w = info.weight(x, y)
            cost += 1.0 if w > 0.9 else 0.45 if w > 0.6 else 0.1 if w > 0.2 else 0.0
        elif any(inside(o, x, y) for o in others):
            cost += OTHER_ART
        else:
            cost += GUTTER
    return cost / max(1, len(pts))


# -- who is where ------------------------------------------------------------------------------
SIDE_WORDS = {"left": "left", "right": "right", "centre": "centre", "center": "centre", "middle": "centre"}


def aliases(bible, cid):
    """Words that can name a character in blocking text: name parts plus girl/boy/man/woman..."""
    c = (bible.get("characters") or {}).get(cid) or {}
    ident = str(c.get("identity", ""))
    name, _, rest = ident.partition(":")
    words = {w.lower() for w in re.findall(r"[A-Za-z]+", name) if len(w) > 2}
    words |= {w for w in re.findall(r"\b(girl|boy|man|woman|baby|toddler|child|knight|nurse|priest|"
                                    r"lady|lord|maid|groom|dragon)\b", rest.lower())}
    words.add(cid.lower())
    return words


def speaker_face(panel, speaker, info, bible):
    """The face box (image fractions) of the speaker, or None when it can't be told."""
    if info is None or not info.faces or speaker in (None, "offpanel"):
        return None
    chars = panel.get("characters") or []
    if speaker not in chars:
        return None
    faces = sorted(info.faces, key=lambda f: (f[0] + f[2]) / 2)
    if len(chars) == 1 or len(faces) == 1:
        return max(faces, key=lambda f: (f[2] - f[0]) * (f[3] - f[1])) if len(chars) == 1 else (
            faces[0] if len(faces) == 1 else None)
    # match blocking clauses ("the old knight stands on the left; the girl ... on the right") to characters
    side_of = {}
    clauses = re.split(r"[;.]|,\s(?=the\b)", str(panel.get("blocking", "")).lower())
    unmatched = []
    for cl in clauses:
        side = next((SIDE_WORDS[w] for w in SIDE_WORDS if re.search(rf"\b{w}\b", cl)), None)
        if not side:
            continue
        toks = set(re.findall(r"[a-z]+", cl))
        # an aka phrase ("the older sister") names one character more surely than a word ("girl")
        who = [c for c in chars if any(re.search(rf"\b{re.escape(str(a).lower())}\b", cl) for a in
                                       ((bible.get("characters") or {}).get(c) or {}).get("aka", []))]
        if len(who) != 1:
            who = [c for c in chars if aliases(bible, c) & toks]
        if len(who) == 1:
            side_of[who[0]] = side
        else:
            unmatched.append(side)
    rest = [c for c in chars if c not in side_of]
    if len(rest) == 1 and len(unmatched) == 1:
        side_of[rest[0]] = unmatched[0]
    side = side_of.get(speaker)
    if not side:
        return None
    return {"left": faces[0], "right": faces[-1], "centre": faces[len(faces) // 2]}[side]


def mouth(info, face):
    x = (face[0] + face[2]) / 2
    y = face[1] + (face[3] - face[1]) * 0.78
    return info.to_strip(x, y)


def place(it, info, others, taken, prev, strip_w, margin, below_limit):
    """Choose it.cx, it.cy. Returns the chosen cost, or None when no candidate fits."""
    r = info.rect
    rx, ry = it.w / 2, it.h / 2
    target = getattr(it, "auto_target", None)
    # Everything but coverage is cheap, so score that first and then test coverage from the most
    # promising spot down, stopping once the rest can't win (coverage never lowers a cost).
    spots = []
    min_cy = prev.rect[1] + ry + 0.45 * prev.h if prev is not None else -1e9
    xs = range(int(margin + rx), int(strip_w - margin - rx) + 1, 16)
    y_lo, y_hi = int(r[1] - ry * 0.9), int(min(r[3] + ry * 0.9, below_limit - ry))
    # only what this balloon or its tail could reach matters, not the whole strip
    reach = ry + min(rx, ry) + 140
    taken = [o.rect for o in taken if o.rect[3] > y_lo - reach and o.rect[1] < y_hi + reach]
    others = [o for o in others if o[3] > y_lo - reach and o[1] < y_hi + reach]
    for cy in range(y_lo, y_hi + 1, 12):
        if cy < min_cy:
            continue
        for cx in xs:
            rect = (cx - rx, cy - ry, cx + rx, cy + ry)
            if any(not (rect[2] + 8 <= o[0] or o[2] + 8 <= rect[0] or
                        rect[3] + 8 <= o[1] or o[3] + 8 <= rect[1]) for o in taken):
                continue
            # the balloon must touch its own panel: keep its centre within the panel's span
            if not (r[0] - rx * 0.3 <= cx <= r[2] + rx * 0.3 and r[1] - ry * 0.8 <= cy <= r[3] + ry * 0.8):
                continue
            cost = 0.0
            if target:
                d = math.hypot(cx - target[0], cy - target[1])
                cost += TAIL_W * max(0.0, d - min(rx, ry)) / strip_w
                # sitting nearer someone else's face makes the balloon read as theirs
                if any(math.hypot(cx - o[0], cy - o[1]) < d for o in getattr(it, "other_mouths", ())):
                    cost += WRONG_FACE
                # the tail (balloon to speaker, up to its drawn length) must not run through another balloon
                L = min(d, min(rx, ry) + 120)
                ux, uy = (target[0] - cx) / (d or 1), (target[1] - cy) / (d or 1)
                pts = [(cx + ux * L * f, cy + uy * L * f) for f in (0.55, 0.7, 0.85, 1.0)]
                if any(inside(o, x, y) for o in taken for x, y in pts):
                    cost += TAIL_CROSS
            cost += ORDER_W * (cy - r[1]) / max(1, r[3] - r[1])
            if it.kind == "narration":     # captions like the top of the panel
                cost += ORDER_W * 2 * (cy - r[1]) / max(1, r[3] - r[1])
            spots.append((cost, len(spots), cx, cy))
    best = None
    for cost, n, cx, cy in sorted(spots):
        if best is not None and cost > best[0]:
            break
        full = (cost + COVER_W * coverage(cx, cy, rx, ry, info, others), n, cx, cy)
        if best is None or full < best:
            best = full
    if best is None:
        return None
    it.cx, it.cy = best[2], best[3]
    if target:
        it.target = target
    return best[0]
