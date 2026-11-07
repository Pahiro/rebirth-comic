#!/usr/bin/env python3
"""Letter a comic part as a vertical webtoon strip.

Reads parts/part-NN.yaml, stacks panels/NN-<id>.(png|jpg|webp) top to bottom
and draws the text[] items: speech/shout/whisper balloons with tails,
thought clouds, narration boxes and SFX. Dialogue is never baked into the
generated art; it is lettered here so it is legible and consistently placed.

Usage:
  letter.py COMIC_DIR PART [--width 800] [--slice 1280] [--font F] [--bold F] [--italic F]

Writes COMIC_DIR/out/part-NN/strip.png plus slice-NN.jpg pieces cut in
gutters (never through a balloon) for phone reading / messaging apps.

text[] item fields:
  type:  speech | shout | whisper | thought | narration | sfx
  text:  the words
  speaker: character id or 'offpanel' (informational; offpanel gets no tail)
  pos:   inside the panel  -> top-left top top-right mid-left mid mid-right
                              bottom-left bottom bottom-right
         in the white gutter -> above-left above above-right
                              below-left below below-right
         Defaults: narration 'top-left' (a caption inside the panel), sfx 'mid', balloons alternate
         top-left / top-right.
  to:    [x, y] fractions of the panel (0..1) where the speaker's mouth is;
         the tail points there. Omit for no-tail / default short tail.
  at:    [x, y] fractions of the panel: exact centre of an in-panel element (set by dragging it
         in the editor app); it overrides pos and is left out of the automatic stacking.
  size:  text size multiplier (1.2 = 20% bigger); the balloon grows with it.
  wrap:  line width as a fraction of the panel's lettering width (default 0.40, narration 0.62):
         smaller makes a taller, narrower balloon, larger a wider, flatter one.
  angle: (sfx only) rotation in degrees.  color: (sfx only) fill colour.
  style: dragon | ember | smoulder | scales | storm | grove | tide | rot | shade | dawn: a special-voice
         balloon. Defaults to the speaker's `balloon:` in bible.yaml, so set it there once.
         The elder-dragon styles (storm, grove, tide...) are plain themed colours on ordinary lines and
         get their ornament border (lightning, flowers, bubbles...) on a shout or with ornate: true.
  ornate: true gives a speech line its style's ornament border without making it a shout.
  break: true puts a top/bottom balloon or caption across the panel border.

Panel framing (manhwa layout, composed per scene):
  frame:  full (default, art's own ratio) | wide (short strip, action) | tall (reveal)
          | inset (narrow close-up for a reaction, alternates sides) | half (two in a row)
          | bleed (no border, for big moments)
  gap:    tight | normal | pause | scene. Default: from frame and scene_break
          (tall -> pause; wide/inset/half -> tight)
  overlap: 0.15  (inset only) pulls it up over the previous panel
  align:  left | right (inset)   focus: [x, y] crop centre   tilt: degrees (slanted edges)
  ratio:  override height/width
"""
import argparse
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

import yaml
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SS = 3                 # supersampling factor for balloon layers (anti-aliasing)
STROKE = 3             # balloon outline width at 1x
GAP = 14               # vertical gap between stacked balloons
GUTTER = 70            # normal space between panels
SCENE_GUTTER = 300     # space at a scene break
MARGIN = 18            # keep balloons this far from the strip edges
INK = (20, 20, 20, 255)
PAPER = (255, 255, 255, 255)
NARRATION_FILL = (255, 247, 220, 255)

# Balloon styles for special voices (a dragon, a god, a radio). Set per item with style:, or per
# speaker with `balloon: <style>` on the character in bible.yaml. Applies to speech/shout/whisper.
#   edge:   jagged | charred | scales      fill/border/text: RGBA     glow: outer glow colour or None
BALLOON_STYLES = {
    "ember":    {"edge": "jagged",  "fill": (12, 10, 10, 255), "border": (190, 30, 24, 255),
                 "text": (242, 232, 214, 255), "glow": None, "border_w": 1.4},
    "smoulder": {"edge": "charred", "fill": (14, 11, 10, 250), "border": (120, 22, 14, 255),
                 "text": (255, 205, 120, 255), "glow": (255, 96, 20, 210), "border_w": 0.6},
    "scales":   {"edge": "scales",  "fill": (12, 10, 10, 255), "border": (150, 24, 20, 255),
                 "text": (242, 232, 214, 255), "glow": None, "border_w": 1.2},
    # a dragon's voice: charred and glowing when it speaks, jagged teeth when it roars
    "dragon":   {"edge": "charred", "shout_edge": "jagged", "fill": (14, 11, 10, 250),
                 "border": (150, 26, 16, 255), "text": (255, 205, 120, 255), "glow": (255, 96, 20, 210),
                 "border_w": 0.8},
    # The other Elder dragons. Ordinary lines: a smooth balloon in the dragon's colours. Impact moments
    # (a shout, or ornate: true): the same colours plus an ornament border drawn round the rim.
    "storm":    {"edge": "smooth", "fill": (255, 245, 196, 255), "border": (196, 146, 18, 255),
                 "text": (46, 34, 8, 255), "glow": None, "border_w": 1.0, "ornament": "lightning"},   # Ythril
    "grove":    {"edge": "smooth", "fill": (226, 242, 214, 255), "border": (66, 116, 48, 255),
                 "text": (24, 44, 18, 255), "glow": None, "border_w": 1.0, "ornament": "flowers"},    # Ostrakar
    "tide":     {"edge": "smooth", "fill": (214, 230, 246, 255), "border": (28, 70, 132, 255),
                 "text": (12, 30, 64, 255), "glow": None, "border_w": 1.0, "ornament": "bubbles"},    # Sarneth
    "rot":      {"edge": "charred", "fill": (214, 214, 170, 255), "border": (92, 96, 40, 255),
                 "text": (40, 40, 16, 255), "glow": None, "border_w": 1.0},                           # Morvaine
    "shade":    {"edge": "smooth", "fill": (40, 40, 46, 235), "border": (90, 90, 100, 255),
                 "text": (200, 200, 208, 255), "glow": None, "border_w": 0.6},                        # Hesk
    "dawn":     {"edge": "smooth", "fill": (255, 250, 232, 255), "border": (190, 150, 60, 255),
                 "text": (60, 44, 14, 255), "glow": None, "border_w": 0.8},                           # Auren
}

FONT_CANDIDATES = {
    "regular": ["/usr/share/fonts/noto/NotoSans-Regular.ttf",
                "/usr/share/fonts/TTF/DejaVuSans.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"],
    "bold": ["/usr/share/fonts/noto/NotoSans-Bold.ttf",
             "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
    "italic": ["/usr/share/fonts/noto/NotoSans-Italic.ttf",
               "/usr/share/fonts/TTF/DejaVuSans-Oblique.ttf",
               "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf"],
}
FC_PATTERN = {"regular": "sans", "bold": "sans:bold", "italic": "sans:italic", "sfx": "sans:bold"}
FONT_DIR = Path(__file__).resolve().parent.parent / "fonts"
# Lettering presets bundled in ../fonts: (regular, bold, italic, sfx, size scale).
# animeace: Blambot's free-for-indie manga/manhwa translation font (not for commercial
# use; switch to komika or comicneue if the comic is ever sold). Bangers for SFX.
PRESETS = {
    "animeace": ("animeace2_reg.ttf", "animeace2_bld.ttf", "animeace2_ital.ttf", "Bangers-Regular.ttf", 0.88),
    "komika": ("KOMTXT__.ttf", "KOMTXTB_.ttf", "KOMTXTI_.ttf", "Bangers-Regular.ttf", 1.08),
    "comicneue": ("ComicNeue-Regular.ttf", "ComicNeue-Bold.ttf", "ComicNeue-Italic.ttf", "Bangers-Regular.ttf", 1.08),
}
DEFAULT_PRESET = "animeace"


def preset_fonts(name):
    """Paths for a bundled preset, or None (fall back to system sans) if it's missing."""
    if name == "system" or name not in PRESETS:
        return None
    *files, scale = PRESETS[name]
    paths = dict(zip(("regular", "bold", "italic", "sfx"), (FONT_DIR / f for f in files)))
    return ({k: str(v) for k, v in paths.items()}, scale) if all(v.exists() for v in paths.values()) else None


def find_font(style, override):
    if override:
        return override
    for p in FONT_CANDIDATES.get(style, FONT_CANDIDATES["bold"]):
        if Path(p).exists():
            return p
    if shutil.which("fc-match"):
        out = subprocess.run(["fc-match", "-f", "%{file}", FC_PATTERN[style]],
                             capture_output=True, text=True).stdout.strip()
        if out:
            return out
    sys.exit(f"no {style} font found; pass --{style if style != 'regular' else 'font'} PATH")


# Stand-ins for characters a lettering font may lack (Anime Ace has no em dash).
GLYPH_FALLBACK = {"\u2014": "--", "\u2013": "-", "\u00b7": "-", "\u2026": "...", "\u2018": "'",
                  "\u2019": "'", "\u201c": '"', "\u201d": '"'}


class Fonts:
    def __init__(self, paths, size):
        self.paths, self.size = paths, size
        self._cmaps = {}

    def safe(self, text, style):
        """Swap characters the font can't draw for plain stand-ins instead of tofu boxes.
        Markdown emphasis (*word*) from the prose is dropped: lettering is all caps anyway."""
        text = re.sub(r"\*+([^*]+)\*+", r"\1", text)
        if style not in self._cmaps:
            try:
                from fontTools.ttLib import TTFont
                self._cmaps[style] = set(TTFont(self.paths[style], fontNumber=0).getBestCmap())
            except Exception:                  # no fontTools or odd font: leave text alone
                self._cmaps[style] = None
        cmap = self._cmaps[style]
        if not cmap:
            return text
        return "".join(c if ord(c) in cmap or c.isspace() else GLYPH_FALLBACK.get(c, c) for c in text)

    def get(self, style, size=None, scale=1):
        return ImageFont.truetype(self.paths[style], int((size or self.size) * scale))


def wrap(text, font, max_w):
    lines, cur = [], ""
    for word in str(text).split():
        trial = f"{cur} {word}".strip()
        if font.getlength(trial) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def balanced_wrap(text, font, max_w):
    """Greedy wrap, then narrow the width as far as possible without adding a line,
    so a balloon doesn't end on a single orphaned word."""
    lines = wrap(text, font, max_w)
    if len(lines) < 2:
        return lines
    lo, hi = 40, max_w
    while hi - lo > 4:
        mid = (lo + hi) / 2
        if len(wrap(text, font, mid)) <= len(lines):
            hi = mid
        else:
            lo = mid
    return wrap(text, font, hi)


def text_block(lines, font):
    asc, desc = font.getmetrics()
    lh = int((asc + desc) * 1.12)
    w = max(font.getlength(l) for l in lines) if lines else 0
    return w, lh * len(lines), lh


def draw_lines(draw, lines, font, cx, cy, lh, fill=INK):
    total = lh * len(lines)
    y = cy - total / 2
    for l in lines:
        draw.text((cx, y + lh / 2), l, font=font, fill=fill, anchor="mm")
        y += lh


class Item:
    """One lettering element, measured; rendered later once positioned."""

    def __init__(self, spec, fonts, strip_w):
        self.spec = spec
        self.kind = spec.get("type", "speech")
        self.target = None          # absolute tail target, set at layout time
        self.voice = spec.get("style")   # balloon style; layout() fills in the speaker's default
        style = {"shout": "bold", "sfx": "sfx", "narration": "italic"}.get(self.kind, "regular")
        size = fonts.size * (2.1 if self.kind == "sfx" else 1.08 if self.kind == "shout" else 1) * float(spec.get("size", 1))
        self.style, self.fsize = style, size
        font = fonts.get(style, size)
        self.base = strip_w
        max_w = strip_w * float(spec.get("wrap") or (0.62 if self.kind == "narration" else 0.40))
        self.lines = balanced_wrap(fonts.safe(spec.get("text", ""), style), font, max_w)
        tw, th, self.lh = text_block(self.lines, font)
        self.tw = tw
        if self.kind == "narration":
            self.w, self.h = tw + 36, th + 26
        elif self.kind == "sfx":
            self.w, self.h = tw + 20, th + 10
        else:
            # ellipse that circumscribes the text box, with breathing room
            k = 1.18 if self.kind == "thought" else 1.0
            self.rx = (tw / 2) * 1.30 * k + 16
            self.ry = (th / 2) * 1.40 * k + 14
            self.w, self.h = 2 * self.rx, 2 * self.ry
        self.cx = self.cy = 0

    @property
    def rect(self):
        return (self.cx - self.w / 2, self.cy - self.h / 2, self.cx + self.w / 2, self.cy + self.h / 2)

    def render(self, canvas, fonts):
        if self.kind == "sfx":
            return self._render_sfx(canvas, fonts)
        # draw in a local supersampled RGBA layer, then downsample and composite
        tail = None
        if self.target and self.kind != "narration" and self.spec.get("speaker") != "offpanel":
            tail = (self.target[0] - self.cx, self.target[1] - self.cy)
        pad = 20 + (0.45 * min(self.rx, self.ry) if self.kind == "thought" else 0)   # cloud puffs stick out
        if self.voice in BALLOON_STYLES:
            pad += 26                                                                  # spikes and glow
            if self._ornament(BALLOON_STYLES[self.voice]):
                pad += 30                                                              # the ornament ring
        ext_x = [-self.w / 2 - pad, self.w / 2 + pad]
        ext_y = [-self.h / 2 - pad, self.h / 2 + pad]
        tip = None
        if tail:
            tip = self._tail_tip(tail)
            ext_x += [tip[0] - pad, tip[0] + pad]
            ext_y += [tip[1] - pad, tip[1] + pad]
        x0, x1, y0, y1 = min(ext_x), max(ext_x), min(ext_y), max(ext_y)
        lw, lh = int((x1 - x0) * SS), int((y1 - y0) * SS)
        layer = Image.new("RGBA", (lw, lh), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        ox, oy = -x0 * SS, -y0 * SS        # local centre in layer pixels
        s = STROKE * SS
        font = fonts.get(self.style, self.fsize, SS)

        style = BALLOON_STYLES.get(self.voice or "") if self.kind in ("speech", "shout", "whisper") else None
        if style:
            self._styled(layer, ox, oy, s, tip, style)
            draw_lines(d, self.lines, font, ox, oy, self.lh * SS, fill=style["text"])
            small = layer.resize((max(1, lw // SS), max(1, lh // SS)), Image.LANCZOS)
            canvas.alpha_composite(small, (int(self.cx + x0), int(self.cy + y0)))
            return
        if self.kind == "narration":
            box = (ox - self.w / 2 * SS, oy - self.h / 2 * SS, ox + self.w / 2 * SS, oy + self.h / 2 * SS)
            d.rectangle(box, fill=NARRATION_FILL, outline=INK, width=int(s * 0.8))
        elif self.kind == "thought":
            self._cloud(d, ox, oy, s, tip)
        elif self.kind == "shout":
            self._burst(d, ox, oy, s, tip)
        else:
            self._ellipse(d, ox, oy, s, tip, dashed=self.kind == "whisper")
        draw_lines(d, self.lines, font, ox, oy, self.lh * SS)

        small = layer.resize((max(1, lw // SS), max(1, lh // SS)), Image.LANCZOS)
        canvas.alpha_composite(small, (int(self.cx + x0), int(self.cy + y0)))

    # -- shapes ---------------------------------------------------------
    def _tail_tip(self, vec):
        dist = math.hypot(*vec) or 1
        ux, uy = vec[0] / dist, vec[1] / dist
        # distance from centre to ellipse edge along the tail direction
        edge = 1 / math.sqrt((ux / (self.w / 2)) ** 2 + (uy / (self.h / 2)) ** 2)
        length = max(28, min(dist - edge - 12, 110))
        if self.kind == "thought":
            length = max(40, min(dist - edge - 8, 90))
        return (ux * (edge + length), uy * (edge + length))

    def _tail_poly(self, ox, oy, tip):
        ang = math.atan2(tip[1] / (self.ry or 1), tip[0] / (self.rx or 1))
        spread = 0.22
        base = [(ox + 0.8 * self.rx * SS * math.cos(ang + a), oy + 0.8 * self.ry * SS * math.sin(ang + a))
                for a in (-spread, spread)]
        tipp = (ox + tip[0] * SS, oy + tip[1] * SS)
        return [base[0], tipp, base[1]]

    def _ellipse(self, d, ox, oy, s, tip, dashed=False):
        rx, ry = self.rx * SS, self.ry * SS
        box = (ox - rx, oy - ry, ox + rx, oy + ry)
        if dashed:
            d.ellipse(box, fill=PAPER)
            for a in range(0, 360, 14):
                d.arc(box, a, a + 8, fill=INK, width=int(s * 0.8))
        else:
            d.ellipse(box, fill=PAPER, outline=INK, width=s)
        if tip:
            d.polygon(self._tail_poly(ox, oy, tip), fill=PAPER, outline=INK, width=s)
            inner = (ox - rx + s, oy - ry + s, ox + rx - s, oy + ry - s)
            d.ellipse(inner, fill=PAPER)

    def _burst(self, d, ox, oy, s, tip):
        rx, ry = self.rx * SS * 1.05, self.ry * SS * 1.1
        pts = []
        n = 22
        for i in range(n * 2):
            a = math.pi * i / n
            k = 1.0 if i % 2 == 0 else 0.84
            pts.append((ox + rx * k * math.cos(a), oy + ry * k * math.sin(a)))
        d.polygon(pts, fill=PAPER, outline=INK, width=s)
        if tip:
            d.polygon(self._tail_poly(ox, oy, tip), fill=PAPER, outline=INK, width=s)
            d.ellipse((ox - rx * 0.8, oy - ry * 0.8, ox + rx * 0.8, oy + ry * 0.8), fill=PAPER)

    def _cloud(self, d, ox, oy, s, tip):
        rx, ry = self.rx * SS * 0.9, self.ry * SS * 0.85
        n = max(9, int((rx + ry) / (22 * SS)))
        puffs = []
        for i in range(n):
            a = 2 * math.pi * i / n
            r = min(rx, ry) * 0.42
            puffs.append((ox + rx * math.cos(a), oy + ry * math.sin(a), r))
        for x, y, r in puffs:
            d.ellipse((x - r - s, y - r - s, x + r + s, y + r + s), fill=INK)
        d.ellipse((ox - rx - s, oy - ry - s, ox + rx + s, oy + ry + s), fill=INK)
        for x, y, r in puffs:
            d.ellipse((x - r, y - r, x + r, y + r), fill=PAPER)
        d.ellipse((ox - rx, oy - ry, ox + rx, oy + ry), fill=PAPER)
        if tip:   # trail of shrinking bubbles instead of a pointed tail
            tx, ty = tip[0] * SS, tip[1] * SS
            for f, r in ((0.55, 11), (0.78, 7), (1.0, 4)):
                x, y = ox + tx * f, oy + ty * f
                r *= SS
                d.ellipse((x - r, y - r, x + r, y + r), fill=PAPER, outline=INK, width=int(s * 0.8))

    def _outline_pts(self, ox, oy, edge):
        """Closed outline of a special-voice balloon around (ox, oy), in layer pixels."""
        import random
        rng = random.Random(hash(self.spec.get("text", "")) & 0xFFFF)     # stable per line
        shout = self.kind == "shout"
        rx, ry = self.rx * SS * (1.06 if shout else 1.0), self.ry * SS * (1.1 if shout else 1.0)
        pts = []
        if edge == "jagged":          # sharp irregular teeth; deeper for a shout
            n = 30 if shout else 24
            for i in range(n * 2):
                a = math.pi * i / n + rng.uniform(-0.04, 0.04)
                k = 1.0 + rng.uniform(0.02, 0.10) if i % 2 == 0 else (0.80 if shout else 0.90) + rng.uniform(-0.02, 0.02)
                pts.append((ox + rx * k * math.cos(a), oy + ry * k * math.sin(a)))
        elif edge == "charred":       # ragged, burnt-paper edge
            n = 90
            for i in range(n):
                a = 2 * math.pi * i / n
                k = 1.0 + 0.035 * math.sin(7 * a + 1.3) + 0.025 * math.sin(13 * a) + rng.uniform(-0.03, 0.03)
                if shout:
                    k += 0.08 if i % 6 == 0 else 0
                pts.append((ox + rx * k * math.cos(a), oy + ry * k * math.sin(a)))
        elif edge == "smooth":        # a plain ellipse (the colours carry the voice)
            n = 120
            for i in range(n):
                a = 2 * math.pi * i / n
                pts.append((ox + rx * math.cos(a), oy + ry * math.sin(a)))
        else:                         # scales: a ring of pointed scallops, points outward
            n = 14 if shout else 11
            for i in range(n):
                for j in range(8):
                    f = j / 8
                    a = 2 * math.pi * (i + f) / n
                    k = 0.92 + 0.12 * math.sin(math.pi * f) ** 0.6 + (0.06 if f == 0 else 0)
                    pts.append((ox + rx * k * math.cos(a), oy + ry * k * math.sin(a)))
        return pts

    def _styled(self, layer, ox, oy, s, tip, st):
        mask = Image.new("L", layer.size, 0)
        md = ImageDraw.Draw(mask)
        edge = st.get("shout_edge", st["edge"]) if self.kind == "shout" else st["edge"]
        md.polygon(self._outline_pts(ox, oy, edge), fill=255)
        if tip:
            poly = self._tail_poly(ox, oy, tip)
            if edge == "jagged":           # a crooked, lightning-like tail
                (bx0, by0), (tx, ty), (bx1, by1) = poly
                mx, my = (bx0 + bx1) / 2, (by0 + by1) / 2
                kx, ky = mx + (tx - mx) * 0.55 + (ty - my) * 0.12, my + (ty - my) * 0.55 - (tx - mx) * 0.12
                poly = [(bx0, by0), (kx, ky), (tx, ty), (kx + (bx1 - bx0) * 0.15, ky + (by1 - by0) * 0.15), (bx1, by1)]
            md.polygon(poly, fill=255)
        bw = max(3, int(s * st["border_w"])) | 1
        rim = mask.filter(ImageFilter.MaxFilter(bw * 2 + 1))
        if st.get("glow"):
            halo = rim.filter(ImageFilter.MaxFilter(7 * SS | 1)).filter(ImageFilter.GaussianBlur(9 * SS))
            g = Image.new("RGBA", layer.size, st["glow"])
            g.putalpha(halo.point(lambda v: int(v * st["glow"][3] / 255)))
            layer.alpha_composite(g)
        layer.paste(Image.new("RGBA", layer.size, st["border"]), (0, 0), rim)
        layer.paste(Image.new("RGBA", layer.size, st["fill"]), (0, 0), mask)
        orn = self._ornament(st)
        if orn:
            ORNAMENTS[orn](self, layer, ox, oy, tip)

    def _ornament(self, st):
        if self.kind not in ("speech", "shout", "whisper"):
            return None
        return st.get("ornament") if (self.kind == "shout" or self.spec.get("ornate")) else None

    def _ring(self, ox, oy, a, k):
        """A point at angle a on the balloon ellipse scaled by k (1 = on the rim), in layer pixels."""
        rx, ry = self.rx * SS * (1.06 if self.kind == "shout" else 1.0), self.ry * SS * (1.1 if self.kind == "shout" else 1.0)
        return ox + rx * k * math.cos(a), oy + ry * k * math.sin(a)

    def _rng(self, salt=0):
        import random
        return random.Random((hash(self.spec.get("text", "")) + salt) & 0xFFFFFF)

    def _free_angles(self, tip, n, rng, avoid=0.45):
        """n roughly even angles round the rim, jittered, skipping the tail's root."""
        ta = math.atan2(tip[1] / (self.ry or 1), tip[0] / (self.rx or 1)) if tip else None
        out, start = [], rng.uniform(0, 2 * math.pi)
        for i in range(n):
            a = start + 2 * math.pi * i / n + rng.uniform(-0.12, 0.12)
            if ta is not None and abs((a - ta + math.pi) % (2 * math.pi) - math.pi) < avoid:
                continue
            out.append(a)
        return out

    def _orn_lightning(self, layer, ox, oy, tip):
        """Crackling forked lightning running round the rim, in broken arcs."""
        rng = self._rng(1)
        fx = Image.new("RGBA", layer.size, (0, 0, 0, 0))
        glow = Image.new("RGBA", layer.size, (0, 0, 0, 0))
        fd, gd = ImageDraw.Draw(fx), ImageDraw.Draw(glow)
        bolts = []
        n = 96
        a0 = rng.uniform(0, 2 * math.pi)
        i = 0
        while i < n:   # arcs of 10-22 steps with short gaps between them
            run = rng.randint(10, 22)
            pts = []
            for j in range(run + 1):
                a = a0 + 2 * math.pi * (i + j) / n
                pts.append(self._ring(ox, oy, a + rng.uniform(-0.012, 0.012), 1.06 + rng.uniform(-0.05, 0.10)))
            bolts.append((pts, 1.0))
            for _ in range(rng.randint(2, 3)):       # forks shooting outward
                j = rng.randint(1, run - 1)
                a = a0 + 2 * math.pi * (i + j) / n
                k, fork = 1.05, [pts[j]]
                da = rng.choice((-1, 1)) * 0.05
                for _ in range(rng.randint(2, 4)):
                    k += rng.uniform(0.07, 0.13)
                    a += da + rng.uniform(-0.05, 0.05)
                    fork.append(self._ring(ox, oy, a, k))
                bolts.append((fork, 0.6))
            i += run + rng.randint(2, 6)
        for pts, w in bolts:
            gd.line(pts, fill=(255, 210, 30, 230), width=int(18 * SS * w), joint="curve")
            fd.line(pts, fill=(226, 156, 8, 255), width=max(2, int(7 * SS * w)), joint="curve")
            fd.line(pts, fill=(255, 253, 236, 255), width=max(1, int(3 * SS * w)), joint="curve")
        layer.alpha_composite(glow.filter(ImageFilter.GaussianBlur(6 * SS)))
        layer.alpha_composite(glow.filter(ImageFilter.GaussianBlur(2 * SS)))
        layer.alpha_composite(fx)

    def _orn_flowers(self, layer, ox, oy, tip):
        """A vine round the rim with leaves and small five-petal flowers.
        Stand-in shapes; drop transparent PNGs into ../ornaments/flowers/ to stamp real art instead."""
        rng = self._rng(2)
        d = ImageDraw.Draw(layer)
        vine = [self._ring(ox, oy, 2 * math.pi * i / 160, 1.04 + 0.025 * math.sin(2 * math.pi * i / 160 * 11))
                for i in range(161)]
        d.line(vine, fill=(52, 92, 36, 255), width=int(4 * SS), joint="curve")
        art = sorted((Path(__file__).resolve().parent.parent / "ornaments" / "flowers").glob("*.png"))
        leaf_c = [(70, 128, 52, 255), (98, 156, 64, 255), (54, 104, 40, 255)]
        for a in self._free_angles(None, 30, rng, 0):
            cx, cy = self._ring(ox, oy, a, 1.05)
            L, W = rng.uniform(20, 27) * SS, rng.uniform(7, 10) * SS
            t = a + math.pi / 2 + rng.choice((-1, 1)) * rng.uniform(0.5, 1.0)   # leaf points along the vine, tilted out
            pts = []
            for j in range(13):
                f = j / 12
                u, v = L * (f - 0.2), W * math.sin(math.pi * f) * (1 if j < 13 else -1)
                pts.append((cx + u * math.cos(t) - v * math.sin(t), cy + u * math.sin(t) + v * math.cos(t)))
            for j in range(12, -1, -1):
                f = j / 12
                u, v = L * (f - 0.2), -W * math.sin(math.pi * f)
                pts.append((cx + u * math.cos(t) - v * math.sin(t), cy + u * math.sin(t) + v * math.cos(t)))
            d.polygon(pts, fill=rng.choice(leaf_c), outline=(36, 70, 26, 255))
        petals = [((252, 236, 242, 255), (200, 120, 150, 255)), ((255, 250, 236, 255), (190, 160, 100, 255)),
                  ((246, 200, 214, 255), (176, 92, 120, 255))]
        for a in self._free_angles(tip, max(7, int((self.rx + self.ry) / 18)), rng):
            r = rng.uniform(17, 23) * SS
            cx, cy = self._ring(ox, oy, a, 1.04)
            cx += math.cos(a) * r * 0.35
            cy += math.sin(a) * r * 0.35
            if art:
                im = Image.open(rng.choice(art)).convert("RGBA")
                im = im.resize((int(r * 2.4), int(r * 2.4 * im.height / im.width)), Image.LANCZOS)
                im = im.rotate(rng.uniform(0, 360), expand=True, resample=Image.BICUBIC)
                layer.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
                continue
            fill, line = rng.choice(petals)
            rot = rng.uniform(0, 2 * math.pi)
            for p in range(5):
                t = rot + 2 * math.pi * p / 5
                pts = []
                for j in range(16):
                    q = 2 * math.pi * j / 16
                    u, v = r * 0.5 + r * 0.5 * math.cos(q), r * 0.32 * math.sin(q)
                    pts.append((cx + u * math.cos(t) - v * math.sin(t), cy + u * math.sin(t) + v * math.cos(t)))
                d.polygon(pts, fill=fill, outline=line, width=max(1, int(1.2 * SS)))
            c = r * 0.28
            d.ellipse((cx - c, cy - c, cx + c, cy + c), fill=(244, 190, 40, 255), outline=(170, 110, 20, 255))

    def _orn_bubbles(self, layer, ox, oy, tip):
        """Rising bubbles of every size clinging round the rim, with a foam line."""
        rng = self._rng(3)
        d = ImageDraw.Draw(layer)
        foam = [self._ring(ox, oy, 2 * math.pi * i / 140, 1.03 + 0.02 * math.sin(2 * math.pi * i / 140 * 14))
                for i in range(141)]
        d.line(foam, fill=(250, 253, 255, 255), width=int(4 * SS), joint="curve")
        d.line(foam, fill=(120, 170, 220, 255), width=max(1, int(1.2 * SS)), joint="curve")
        for a in self._free_angles(tip, 34, rng, 0.25):
            r = rng.choice((3, 4, 5, 6, 8, 10, 13)) * SS * rng.uniform(0.85, 1.15)
            k = 1.05 + rng.uniform(0, 0.10) + (0.06 if math.sin(a) < 0 else 0) * rng.random()   # drift upward
            cx, cy = self._ring(ox, oy, a, k)
            cx += math.cos(a) * r * 0.6
            cy += math.sin(a) * r * 0.6
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(226, 240, 252, 220), outline=(28, 70, 132, 255),
                      width=max(1, int(1.6 * SS)))
            h = r * 0.45
            d.arc((cx - r + h * 0.5, cy - r + h * 0.5, cx + r - h * 0.5, cy + r - h * 0.5), 200, 260,
                  fill=(255, 255, 255, 255), width=max(1, int(1.6 * SS)))

    def _render_sfx(self, canvas, fonts):
        font = fonts.get("sfx", self.fsize, SS)
        text = "\n".join(self.lines)
        tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        bb = tmp.multiline_textbbox((0, 0), text, font=font, stroke_width=5 * SS, align="center")
        layer = Image.new("RGBA", (int(bb[2] - bb[0]) + 8 * SS, int(bb[3] - bb[1]) + 8 * SS), (0, 0, 0, 0))
        ImageDraw.Draw(layer).multiline_text(
            (4 * SS - bb[0], 4 * SS - bb[1]), text, font=font, align="center",
            fill=self.spec.get("color", "#e53935"), stroke_width=5 * SS, stroke_fill="white")
        if self.spec.get("angle"):
            layer = layer.rotate(self.spec["angle"], expand=True, resample=Image.BICUBIC)
        small = layer.resize((max(1, layer.width // SS), max(1, layer.height // SS)), Image.LANCZOS)
        canvas.alpha_composite(small, (int(self.cx - small.width / 2), int(self.cy - small.height / 2)))


ORNAMENTS = {"lightning": Item._orn_lightning, "flowers": Item._orn_flowers, "bubbles": Item._orn_bubbles}


def overlaps(a, b, gap=8):
    return not (a[2] + gap <= b[0] or b[2] + gap <= a[0] or a[3] + gap <= b[1] or b[3] + gap <= a[1])


# Manhwa framing. Each frame type gives a width (fraction of the strip) and a
# height/width ratio; None keeps the art's own ratio.
FRAMES = {"full": (1.0, None), "bleed": (1.0, None), "wide": (1.0, 0.45), "tall": (1.0, 1.75),
          "inset": (0.62, 1.0), "half": (None, 1.35)}
GAPS = {"tight": 18, "normal": 56, "pause": 240, "scene": 380}
BORDER = 3
EDGE = 24          # side margin for inset and half panels


def frame_of(panel):
    if panel.get("frame"):
        return panel["frame"]
    return "inset" if panel.get("size") == "inset" else "full"   # older scripts used size: inset


def gap_before(panel, first):
    if first:
        return 24
    if panel.get("gap"):
        return GAPS[panel["gap"]]
    if panel.get("scene_break"):
        return GAPS["scene"]
    f = frame_of(panel)
    return GAPS["pause"] if f == "tall" else GAPS["tight"] if f in ("inset", "half", "wide") else GAPS["normal"]


def find_art(comic, part, panel):
    candidates = [comic / panel["image"]] if panel.get("image") else []
    candidates += [comic / "panels" / f"{part:02d}-{panel['id']}.{ext}" for ext in ("png", "jpg", "jpeg", "webp")]
    return next((c for c in candidates if c.exists()), None)


def cover(img, w, h, focus):
    """Crop to the w:h aspect around focus (fractions), then resize: like CSS object-fit: cover."""
    fx, fy = focus
    scale = max(w / img.width, h / img.height)
    cw, ch = w / scale, h / scale
    x0 = min(max(fx * img.width - cw / 2, 0), img.width - cw)
    y0 = min(max(fy * img.height - ch / 2, 0), img.height - ch)
    return img.crop((round(x0), round(y0), round(x0 + cw), round(y0 + ch))).resize((int(w), int(h)), Image.LANCZOS)


def frame_panel(art, w, h, panel, frame):
    """The art cropped into its frame: border, optional tilted (parallelogram) edges, inset sticker look."""
    w, h = int(w), int(h)
    img = cover(art.convert("RGBA"), w, h, panel.get("focus", (0.5, 0.5)))
    tilt = float(panel.get("tilt", 0))
    dy = abs(w * math.tan(math.radians(tilt)))
    if tilt > 0:
        poly = [(0, dy), (w, 0), (w, h - dy), (0, h)]
    elif tilt < 0:
        poly = [(0, 0), (w, dy), (w, h), (0, h - dy)]
    else:
        poly = [(0, 0), (w, 0), (w, h), (0, h)]
    mask = Image.new("L", (w * SS, h * SS), 0)
    ImageDraw.Draw(mask).polygon([(x * SS, y * SS) for x, y in poly], fill=255)
    img.putalpha(mask.resize((w, h), Image.LANCZOS))
    if frame != "bleed":
        d = ImageDraw.Draw(img)
        if frame == "inset":     # white keyline so the inset reads on top of other art
            d.line(poly + [poly[0]], fill=(255, 255, 255, 255), width=BORDER * 3)
        d.line(poly + [poly[0]], fill=INK, width=BORDER)
    return img


def placeholder(w, h, pid):
    img = Image.new("RGBA", (int(w), int(h)), (200, 200, 205, 255))
    ImageDraw.Draw(img).text((w / 2, h / 2), f"{pid} (no art yet)", fill=(90, 90, 100, 255), anchor="mm",
                             font=ImageFont.load_default(size=28))
    return img


def default_pos(item, idx):
    if item.kind == "narration":
        return "top-left"          # captions sit inside the panel, manhwa style
    if item.kind == "sfx":
        return "mid"
    return "top-left" if idx % 2 == 0 else "top-right"


def h_anchor(pos, w, x0, x1):
    if pos.endswith("left"):
        return x0 + MARGIN + w / 2
    if pos.endswith("right"):
        return x1 - MARGIN - w / 2
    return (x0 + x1) / 2


def inset_sides(panels):
    """Which side each inset panel sits on: its own align:, else alternating through the part
    (starting right). The editor renders a panel with only its neighbours, so it pins these."""
    sides, nxt = {}, "right"
    for p in panels:
        if p.get("skip") or frame_of(p) != "inset":
            continue
        side = p.get("align") or nxt
        sides[p["id"]] = side
        nxt = "left" if side == "right" else "right"
    return sides


def rows_of(panels):
    """Consecutive 'half' panels pair up side by side; everything else gets its own row."""
    rows = []
    for p in panels:
        if (frame_of(p) == "half" and rows and frame_of(rows[-1][-1]) == "half" and len(rows[-1]) < 2
                and not p.get("scene_break")):
            rows[-1].append(p)
        else:
            rows.append([p])
    return rows


def aim_tail(it, rect, side, vert):
    w, h = rect[2] - rect[0], rect[3] - rect[1]
    if it.spec.get("to"):
        it.target = (rect[0] + it.spec["to"][0] * w, rect[1] + it.spec["to"][1] * h)
    elif it.kind in ("speech", "shout", "whisper"):
        it.target = (it.cx + (40 if side == "left" else -40 if side == "right" else 0),
                     it.cy - it.h if vert == "bottom" else it.cy + it.h)   # tails point into the panel


def place_inner(items, rect, panel, notes, strip_w=None):
    """Balloons inside one panel, in reading order, strictly top to bottom. Elements pinned
    with at: go exactly there first; the rest stack around them."""
    taken, last_top = [], None
    w, h = rect[2] - rect[0], rect[3] - rect[1]
    pinned = [it for it in items if it.spec.get("at")]
    for it in pinned:
        it.cx, it.cy = rect[0] + it.spec["at"][0] * w, rect[1] + it.spec["at"][1] * h
        if strip_w:     # a dragged balloon may leave its panel, but never the strip (it would be cut off)
            lo, hi = MARGIN + it.w / 2, strip_w - MARGIN - it.w / 2
            if not lo <= it.cx <= hi:
                cut = it.cx - it.w / 2 < 0 or it.cx + it.w / 2 > strip_w     # really off the strip
                it.cx = min(max(it.cx, lo), max(lo, hi))
                if cut:
                    notes.append(f"{panel['id']}: a balloon was dragged past the strip edge; it was pulled back in")
        aim_tail(it, rect, "left" if it.spec["at"][0] < 0.5 else "right",
                 "bottom" if it.spec["at"][1] > 0.6 else "top")
        taken.append(it)
    for it in items:
        if it in pinned:
            continue
        vert, _, side = it.pos.partition("-")
        if vert not in ("top", "mid", "bottom"):
            vert, side = "mid", vert
        it.cx = h_anchor(side, it.w, rect[0], rect[2])
        it.cy = {"top": rect[1] + 16 + it.h / 2, "mid": (rect[1] + rect[3]) / 2,
                 "bottom": rect[3] - 16 - it.h / 2}[vert]
        if it.spec.get("break") and vert == "top":       # straddle the top border
            it.cy = rect[1] + 6
        elif it.spec.get("break") and vert == "bottom":
            it.cy = rect[3] - 6
        if last_top is not None:
            it.cy = max(it.cy, last_top + it.h / 2 + 0.45 * taken[-1].h)
        while any(overlaps(it.rect, o.rect) for o in taken):
            it.cy += 6
        if it.rect[3] > rect[3] + 10 and not it.spec.get("break"):
            notes.append(f"{panel['id']}: balloons overflow the panel bottom; trim text, use a taller "
                         f"frame, or move some to pos: above/below")
        aim_tail(it, rect, side, vert)
        taken.append(it)
        last_top = it.rect[1]


VOICES = {}     # comic dir -> {character id: balloon style}, from bible.yaml


def load_voices(comic):
    key = str(comic)
    if key not in VOICES:
        f = Path(comic) / "bible.yaml"
        chars = (yaml.safe_load(f.read_text(encoding="utf-8")) or {}).get("characters") or {} if f.exists() else {}
        VOICES[key] = {cid: c["balloon"] for cid, c in chars.items() if isinstance(c, dict) and c.get("balloon")}
    return VOICES[key]


def layout(comic, part, script, fonts, W):
    load_voices(comic)
    notes, placed, all_items = [], [], []
    panels = [p for p in script.get("panels") or [] if not p.get("skip")]
    y = 0
    prev_below = []            # (item, owner rect) waiting for the next gutter
    last_bottom = 0
    inset_side = "right"
    for ri, row in enumerate(rows_of(panels)):
        # boxes for this row
        boxes = []
        for i, panel in enumerate(row):
            f = frame_of(panel)
            if f not in FRAMES:
                sys.exit(f"{panel['id']}: frame must be one of {', '.join(FRAMES)}")
            wf, ratio = FRAMES[f]
            art_path = find_art(comic, part, panel)
            art = Image.open(art_path) if art_path else None
            if not art_path:
                notes.append(f"{panel['id']}: no image found, used placeholder")
            if f == "half":
                w = (W - 3 * EDGE) / 2
                x = EDGE + i * (w + EDGE) if len(row) == 2 else (W - w) / 2
            else:
                w = W * wf
                if f == "inset":
                    side = panel.get("align") or inset_side
                    inset_side = "left" if side == "right" else "right"
                    x = EDGE if side == "left" else W - EDGE - w
                else:
                    x = 0
            r = panel.get("ratio") or ratio or ((art.height / art.width) if art else 1.25)
            boxes.append((panel, f, art, x, w, w * r))
        row_h = max(b[5] for b in boxes)

        # gutter above the row: last row's 'below' items, then this row's 'above' items
        items_by_panel = {}
        above = []
        for panel, _, _, _, w, _ in boxes:
            its = []
            for i, t in enumerate(panel.get("text") or []):
                inner = t.get("at") or not (t.get("pos") or "").startswith(("above", "below"))
                it = Item(t, fonts, min(W, w * 1.6) if inner else W)   # balloons fit their panel
                # the speaker's default balloon style; t itself stays untouched (the editor matches by identity)
                it.voice = t.get("style") or VOICES.get(str(comic), {}).get(t.get("speaker"))
                it.pos = "mid" if t.get("at") else t.get("pos") or default_pos(it, i)
                it.owner = panel["id"]
                its.append(it)
            items_by_panel[panel["id"]] = its
            above += [(it, None) for it in its if it.pos.startswith("above")]
        gutter = prev_below + above
        need = sum(it.h for it, _ in gutter) + GAP * (len(gutter) + 1)
        g = max(gap_before(row[0], ri == 0), need)
        cy = y + (g - need) / 2 + GAP
        for it, owner in gutter:
            side = it.pos.split("-")[-1] if "-" in it.pos else ""
            it.cx = h_anchor(side, it.w, 0, W)
            it.cy = cy + it.h / 2
            cy += it.h + GAP
            it._owner = owner
        top = y + g
        overlap = row[0].get("overlap") if len(row) == 1 and not gutter else None
        if overlap:           # pull an inset up over the previous panel
            top = max(top - float(overlap) * row_h, last_bottom - row_h * 0.5 if last_bottom else top)
        rects = {}
        for panel, f, art, x, w, h in boxes:
            yy = top + (row_h - h) / 2
            img = frame_panel(art, w, h, panel, f) if art else placeholder(w, h, panel["id"])
            if not art and f != "bleed":
                ImageDraw.Draw(img).rectangle((0, 0, img.width - 1, img.height - 1), outline=INK, width=BORDER)
            img.pid = panel["id"]          # lets the editor find this panel in a context render
            placed.append((yy, img, int(x)))
            rects[panel["id"]] = (x, yy, x + w, yy + h)
        for it, owner in gutter:
            if it.spec.get("to"):
                o = owner or rects[row[0]["id"]]
                it.target = (o[0] + it.spec["to"][0] * (o[2] - o[0]), o[1] + it.spec["to"][1] * (o[3] - o[1]))
        for panel, *_ in boxes:
            inner = [it for it in items_by_panel[panel["id"]] if not it.pos.startswith(("above", "below"))]
            place_inner(inner, rects[panel["id"]], panel, notes, W)
            all_items += inner
        all_items += [it for it, _ in gutter]
        prev_below = [(it, rects[p["id"]]) for p, *_ in boxes for it in items_by_panel[p["id"]]
                      if it.pos.startswith("below")]
        last_bottom = top + row_h
        y = max(y + g, last_bottom)

    need = sum(it.h for it, _ in prev_below) + GAP * (len(prev_below) + 1)
    g = max(GAPS["normal"], need)
    cy = y + (g - need) / 2 + GAP
    for it, owner in prev_below:
        side = it.pos.split("-")[-1] if "-" in it.pos else ""
        it.cx = h_anchor(side, it.w, 0, W)
        it.cy = cy + it.h / 2
        cy += it.h + GAP
        if it.spec.get("to"):
            it.target = (owner[0] + it.spec["to"][0] * (owner[2] - owner[0]),
                         owner[1] + it.spec["to"][1] * (owner[3] - owner[1]))
        all_items.append(it)
    bal = [it for it in all_items if it.kind != "sfx"]
    for i, a in enumerate(bal):
        for b in bal[i + 1:]:
            if overlaps(a.rect, b.rect, gap=0):
                notes.append(f"{getattr(a, 'owner', '?')}/{getattr(b, 'owner', '?')}: two balloons overlap "
                             f"(\"{a.spec.get('text', '')[:24]}\" and \"{b.spec.get('text', '')[:24]}\")")
    return placed, all_items, int(y + g), None, notes


def cut_points(height, placed, items):
    """Candidate slice boundaries: middle of each empty gutter span not crossed by a balloon."""
    occupied = sorted((y, y + img.height) for y, img, _ in placed)
    spans, cur = [], 0
    for a, b in occupied:
        if a > cur:
            spans.append((cur, a))
        cur = max(cur, b)
    spans.append((cur, height))
    cuts = []
    for a, b in spans:
        free = [(a, b)]
        for it in items:
            r = it.rect
            nxt = []
            for s_, e in free:
                if r[3] < s_ or r[1] > e:
                    nxt.append((s_, e))
                else:
                    if r[1] - 2 > s_:
                        nxt.append((s_, r[1] - 2))
                    if r[3] + 2 < e:
                        nxt.append((r[3] + 2, e))
            free = nxt
        if free:
            s_, e = max(free, key=lambda f: f[1] - f[0])
            if e - s_ >= 4:
                cuts.append(int((s_ + e) / 2))
    return sorted(set(c for c in cuts if 0 < c < height))


def slice_strip(strip, cuts, max_h):
    pieces, start = [], 0
    H = strip.height
    while H - start > max_h * 1.15:
        ok = [c for c in cuts if start + max_h * 0.5 <= c <= start + max_h]
        if not ok:   # a tall panel: allow a longer slice to reach a gutter before hard-cutting
            ok = [c for c in cuts if start + max_h < c <= start + max_h * 1.6][:1]
        end = max(ok) if ok else start + max_h
        pieces.append(strip.crop((0, start, strip.width, end)))
        start = end
    pieces.append(strip.crop((0, start, strip.width, H)))
    return pieces


def cover_page(W, fonts, title, subtitle, credit):
    """A plain dark title page for the PDF."""
    H = int(W * 1.4)
    img = Image.new("RGB", (W, H), (24, 21, 19))
    d = ImageDraw.Draw(img)
    big = ImageFont.truetype(fonts.paths["sfx"], int(W * 0.12))
    title, subtitle = fonts.safe(title, "sfx"), fonts.safe(subtitle, "bold")
    credit = credit and fonts.safe(credit, "regular")
    lines = wrap(title.upper(), big, W * 0.84)
    lh = big.size * 1.05
    y = H * 0.38 - lh * len(lines) / 2
    for ln in lines:
        d.text((W / 2, y), ln, font=big, fill=(240, 138, 75), anchor="mt")
        y += lh
    sub = ImageFont.truetype(fonts.paths["bold"], int(W * 0.045))
    d.text((W / 2, y + W * 0.05), subtitle.upper(), font=sub, fill=(236, 230, 222), anchor="mt")
    if credit:
        small = ImageFont.truetype(fonts.paths["regular"], int(W * 0.026))
        d.text((W / 2, H - W * 0.12), credit, font=small, fill=(167, 158, 149), anchor="mt")
    return img


def make_fonts(preset_name=DEFAULT_PRESET, size=24, width=800, overrides=None):
    preset = preset_fonts(preset_name)
    paths, scale = preset if preset else ({}, 1.0)
    if not preset and preset_name != "system":
        print(f"NOTE  font preset '{preset_name}' not found in {FONT_DIR}; using system sans")
    for style in ("regular", "bold", "italic", "sfx"):
        override = (overrides or {}).get(style)
        if override or style not in paths:
            paths[style] = find_font(style, override)
    return Fonts(paths, size * scale * width / 800)


def render(comic, part, script, fonts, width=800, bg="#ffffff"):
    """Lay out and letter a script. Returns (RGB strip, placed panels, items, height, notes)."""
    placed, items, height, _, notes = layout(comic, part, script, fonts, width)
    strip = Image.new("RGBA", (width, height), bg)
    for y, img, x in sorted(placed, key=lambda p: (p[1].width < width, p[0])):   # insets on top
        strip.alpha_composite(img, (x, int(y)))
    for it in items:
        it.render(strip, fonts)
    return strip.convert("RGB"), placed, items, height, notes


def write_outputs(strip, placed, items, height, out, max_slice=1280, pdf=None, front=None, long_png=None):
    """strip.png + gutter-cut slices (+ optional PDF, + optional long_png: the cover over the
    whole strip as one image for sharing) into out/. Returns (slice count, pdf path)."""
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("slice-*.jpg"):
        old.unlink()
    strip.save(out / "strip.png")
    n = 0
    if max_slice:
        for n, piece in enumerate(slice_strip(strip, cut_points(height, placed, items), max_slice), 1):
            piece.save(out / f"slice-{n:02d}.jpg", quality=92)
    if pdf:
        pages = [Image.open(p).convert("RGB") for p in sorted(out.glob("slice-*.jpg"))] or [strip]
        if front:
            pages.insert(0, front)
        pages[0].save(pdf, save_all=True, append_images=pages[1:], resolution=96, quality=90)
    if long_png:
        full = strip
        if front:
            if front.width != strip.width:
                front = front.resize((strip.width, round(front.height * strip.width / front.width)))
            full = Image.new("RGB", (strip.width, front.height + strip.height), "white")
            full.paste(front, (0, 0))
            full.paste(strip, (0, front.height))
        full.save(long_png, optimize=True)
    return n, pdf


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("comic_dir", type=Path)
    ap.add_argument("part", type=int)
    ap.add_argument("--width", type=int, default=800)
    ap.add_argument("--slice", type=int, default=1280, help="max slice height (0 = don't slice)")
    ap.add_argument("--size", type=int, default=24, help="dialogue font size in px at --width")
    ap.add_argument("--font")
    ap.add_argument("--bold")
    ap.add_argument("--italic")
    ap.add_argument("--sfx", help="font for sound effects")
    ap.add_argument("--fonts", default=DEFAULT_PRESET, help=f"lettering preset: {', '.join(PRESETS)}, system")
    ap.add_argument("--pdf", action="store_true", help="also write part-NN.pdf (cover + one page per slice)")
    ap.add_argument("--png", action="store_true", help="also write part-NN.png (cover + the whole strip as one long image)")
    ap.add_argument("--title", help="cover title for the PDF, e.g. 'My Comic'")
    ap.add_argument("--credit", help="cover credit line, e.g. 'Story by ColdCypher'")
    ap.add_argument("--out", type=Path, help="write the strip here instead of out/part-NN/")
    ap.add_argument("--bg", default="#ffffff")
    a = ap.parse_args()

    script = yaml.safe_load((a.comic_dir / "parts" / f"part-{a.part:02d}.yaml").read_text(encoding="utf-8"))
    fonts = make_fonts(a.fonts, a.size, a.width,
                       {"regular": a.font, "bold": a.bold, "italic": a.italic, "sfx": a.sfx})
    strip, placed, items, height, notes = render(a.comic_dir, a.part, script, fonts, a.width, a.bg)

    out = a.out or a.comic_dir / "out" / f"part-{a.part:02d}"
    pdf = out / f"part-{a.part:02d}.pdf" if a.pdf else None
    front = cover_page(a.width, fonts, a.title or script.get("title") or "Comic", f"Part {a.part}",
                       a.credit or script.get("credit")) if a.pdf or a.png else None
    long_png = out / f"part-{a.part:02d}.png" if a.png else None
    n, _ = write_outputs(strip, placed, items, height, out, a.slice, pdf, front, long_png)
    if long_png:
        print(f"wrote {long_png}")
    if pdf:
        print(f"wrote {pdf} ({n + 1} pages)")
    for note in notes:
        print(f"NOTE  {note}")
    print(f"wrote {out/'strip.png'} ({a.width}x{height}) and {n} slice(s)")


if __name__ == "__main__":
    main()
