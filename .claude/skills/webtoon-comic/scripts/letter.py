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
  type:  speech | shout | whisper | thought | song | narration | sfx   (song: wavy edge, music notes)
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
  wrap:  line width as a fraction of the panel's lettering width (default 0.40, narration 0.62; short
         balloons are broken over more lines to come out round unless wrap is set):
         smaller makes a taller, narrower balloon, larger a wider, flatter one.
  angle: (sfx only) rotation in degrees.  color: (sfx only) fill colour.
  style: dragon | storm | grove | tide | rot | shade | dawn: a special-voice
         balloon. Defaults to the speaker's `balloon:` in bible.yaml, so set it there once.
         The elder-dragon styles (storm, grove, tide...) are plain themed colours on ordinary lines and
         get their ornament border (lightning, flowers, bubbles...) on a shout or with ornate: true.
  ornate: true gives a speech line its style's ornament border without making it a shout.
  sfx:   impact | roar | metal | fire | pulse | soft | crowd | breath | laugh | wood | whoosh | classic:
         the SFX look. Picked from the word when left out (SFX_RULES); color: overrides its fill.
  break: true puts a top/bottom balloon or caption across the panel border.
  pos: auto, or no pos (the default; a part opts out with auto_place: false): the balloon is placed automatically where it covers the least that matters
         (faces, hands, figures from keepclear.py), inside the frame or spilling out of it, with its tail
         aimed at the speaker's face. --auto does this for every balloon that isn't dragged (at:).

Panel framing (manhwa layout, composed per scene):
  frame:  full (default, art's own ratio) | wide (short strip, action) | tall (reveal)
          | inset (narrow close-up for a reaction, alternates sides) | half (two in a row)
          | bleed (no border, for big moments)
  gap:    tight | normal | pause | scene. Default: from frame and scene_break
          (tall -> pause; wide/inset/half -> tight)
  overlap: 0.15  (inset only) pulls it up over the previous panel
  align:  left | right (inset)   focus: [x, y] crop centre   tilt: degrees (slanted edges)
  mirror: true flips the art left-right (focus and balloons then refer to the flipped picture)
  zoom:   1.3 crops tighter than the frame needs (default 1), leaving room to pan the focus on both
          axes. At 1 the art just fills the frame, so one focus axis has nothing to move.
  ratio:  override height/width
"""
import argparse
import math
import threading
import re
import shutil
import subprocess
import sys
from collections import OrderedDict
from pathlib import Path

import yaml
from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageFilter, ImageFont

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
#   edge:   jagged | charred | inked | smooth      fill/border/text: RGBA     glow: outer glow colour or None
#   fill_hi: lighter painted core (adds grain)     ornament: border drawn on impact lines (ORNAMENTS)
BALLOON_STYLES = {
    # a dragon's voice: charred and glowing when it speaks, jagged teeth when it roars
    "dragon":   {"edge": "charred", "shout_edge": "jagged", "fill": (14, 11, 10, 250),
                 "border": (150, 26, 16, 255), "text": (255, 205, 120, 255), "glow": (255, 96, 20, 210),
                 "border_w": 0.8, "ornament": "sparks", "orn": (255, 120, 30, 255), "orn2": (255, 226, 160, 255)},
    # Wren when draconic power cracks through her voice (rare; set per line with style: ember). Still her own
    # pale balloon, so it reads as HER, but the edge is scorched paper, the rim smoulders and the paper browns
    # toward the edge. A shout cracks into teeth; a shout or ornate: true throws sparks.
    "ember":    {"edge": "charred", "shout_edge": "jagged", "fill": (240, 226, 206, 255), "fill_hi": (252, 248, 240, 255),
                 "border": (46, 24, 14, 255), "text": INK, "glow": (255, 104, 24, 170), "border_w": 0.9,
                 "ornament": "sparks", "orn": (255, 128, 32, 255), "orn2": (255, 232, 170, 255)},
    # The other Elder dragons, drawn to sit in a dark painted manhwa: near-black balloons with a hand-inked
    # edge, faint grain and a lighter core; the dragon's colour is in the rim, text and glow. Ordinary lines
    # are just that; impact moments (a shout, or ornate: true) add the ornament border round the rim.
    "storm":    {"edge": "inked", "fill": (22, 20, 13, 252), "fill_hi": (54, 47, 22, 255), "border": (214, 170, 40, 255),
                 "text": (255, 228, 140, 255), "glow": (255, 196, 40, 110), "border_w": 0.7,
                 "ornament": "lightning", "orn": (226, 170, 30, 255), "orn2": (255, 250, 225, 255)},     # Ythril
    "grove":    {"edge": "inked", "fill": (15, 21, 13, 252), "fill_hi": (36, 52, 30, 255), "border": (112, 150, 72, 255),
                 "text": (206, 230, 176, 255), "glow": None, "border_w": 0.7,
                 "ornament": "flowers", "orn": (64, 96, 44, 255), "orn2": (214, 170, 168, 255)},       # Ostrakar
    "tide":     {"edge": "inked", "fill": (9, 15, 26, 252), "fill_hi": (22, 42, 68, 255), "border": (74, 132, 192, 255),
                 "text": (184, 216, 246, 255), "glow": (60, 120, 200, 90), "border_w": 0.7,
                 "ornament": "bubbles", "orn": (120, 170, 220, 255), "orn2": (220, 236, 250, 255)},     # Sarneth
    "rot":      {"edge": "inked", "fill": (22, 22, 12, 252), "fill_hi": (48, 50, 24, 255), "border": (128, 134, 48, 255),
                 "text": (214, 216, 150, 255), "glow": None, "border_w": 0.7,
                 "ornament": "drips", "orn": (118, 124, 40, 255), "orn2": (164, 170, 70, 255)},         # Morvaine
    "shade":    {"edge": "inked", "fill": (10, 10, 12, 236), "fill_hi": (26, 26, 30, 240), "border": (64, 64, 72, 255),
                 "text": (190, 190, 200, 255), "glow": None, "border_w": 0.5,
                 "ornament": "smoke", "orn": (36, 36, 42, 255), "orn2": (90, 90, 100, 255)},            # Hesk
    "dawn":     {"edge": "inked", "fill": (24, 20, 12, 252), "fill_hi": (62, 52, 28, 255), "border": (222, 186, 100, 255),
                 "text": (255, 240, 204, 255), "glow": (255, 214, 120, 90), "border_w": 0.6,
                 "ornament": "dial", "orn": (222, 186, 100, 255), "orn2": (255, 244, 214, 255)},        # Auren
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


def stable_seed(text):
    """The same number for the same text in every run (Python's hash() changes per process)."""
    import zlib
    return zlib.crc32(str(text).encode("utf-8"))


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


ROUND = 1.45        # balloons without a wrap: aim for this width : height
ROUND_LINES = 4     # only short lines are re-broken to get there; longer ones are tall enough already
ROUND_ONE = 1.7     # one or two rows that can't break any further (a single long word) get taller until this round


def round_wrap(text, font, lines, size_of):
    """Break a short line over more rows while that brings the balloon closer to round."""
    off = lambda ls: abs(math.log(size_of(ls)[0] / size_of(ls)[1] / ROUND))   # noqa: E731
    best = lines
    widest = max((font.getlength(w) for w in str(text).split()), default=0)
    while len(lines) < ROUND_LINES:
        # the widest measure that gives one more row, then evened out
        lo, hi, more = widest, max(font.getlength(l) for l in lines), None
        while hi - lo > 2:
            mid = (lo + hi) / 2
            got = wrap(text, font, mid)
            if len(got) > len(lines):
                lo, more = mid, got
            else:
                hi = mid
        more = more or wrap(text, font, widest)
        if len(more) <= len(lines) or len(more) > ROUND_LINES:
            break
        lines = balanced_wrap(text, font, max(font.getlength(l) for l in more))
        if off(lines) < off(best):
            best = lines
    return best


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
        style = {"shout": "bold", "sfx": "sfx", "narration": "italic", "song": "italic"}.get(self.kind, "regular")
        size = fonts.size * (2.1 if self.kind == "sfx" else 1.08 if self.kind == "shout" else 1) * float(spec.get("size", 1))
        self.style, self.fsize = style, size
        font = fonts.get(style, size)
        self.base = strip_w
        max_w = strip_w * float(spec.get("wrap") or (0.62 if self.kind == "narration" else 0.40))
        text = fonts.safe(spec.get("text", ""), style)
        self.lines = balanced_wrap(text, font, max_w)
        k = 1.18 if self.kind == "thought" else 1.08 if self.kind == "song" else 1.0

        def radii(lines):      # ellipse that circumscribes the text box, with breathing room
            w, h, _ = text_block(lines, font)
            return (w / 2) * 1.30 * k + 16, (h / 2) * 1.40 * k + 14
        rounder = self.kind not in ("narration", "sfx") and not spec.get("wrap") and self.lines
        if rounder:
            self.lines = round_wrap(text, font, self.lines, radii)
        tw, th, self.lh = text_block(self.lines, font)
        self.tw = tw
        if self.kind == "narration":
            self.w, self.h = tw + 36, th + 26
        elif self.kind == "sfx":
            self._sfx = sfx_layer(self, fonts)
            if spec.get("angle"):
                self._sfx = self._sfx.rotate(spec["angle"], expand=True, resample=Image.BICUBIC)
            self.w, self.h = self._sfx.width / SS, self._sfx.height / SS
        else:
            self.rx, self.ry = radii(self.lines)
            if rounder and len(self.lines) <= 2:
                self.ry = max(self.ry, self.rx / ROUND_ONE)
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
        if self.kind == "song":
            pad += 40                                                                  # the notes float off the rim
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
        elif self.kind == "song":
            self._song(d, ox, oy, s, tip)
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

    def _song(self, d, ox, oy, s, tip):
        """Singing: a gently wavy balloon with two or three ink music notes drifting off its rim."""
        rx, ry = self.rx * SS, self.ry * SS
        def wavy(shrink=0.0):
            pts = []
            for i in range(160):
                a = 2 * math.pi * i / 160
                k = 1.0 + 0.04 * math.sin(11 * a)
                pts.append((ox + (rx * k - shrink) * math.cos(a), oy + (ry * k - shrink) * math.sin(a)))
            return pts
        d.polygon(wavy(), fill=PAPER, outline=INK, width=s)
        if tip:
            d.polygon(self._tail_poly(ox, oy, tip), fill=PAPER, outline=INK, width=s)
            d.polygon(wavy(s * 1.2), fill=PAPER)
        rng = self._rng(7)
        ta = math.atan2(tip[1] / (self.ry or 1), tip[0] / (self.rx or 1)) if tip else None
        spots = [a for a in (-0.30, -2.80, -1.15, -1.95)                 # upper right, upper left, top
                 if ta is None or abs((a - ta + math.pi) % (2 * math.pi) - math.pi) > 0.7][:3]
        u = min(self.rx, self.ry) * SS
        for n, a in enumerate(spots):
            x, y = self._ring(ox, oy, a + rng.uniform(-0.08, 0.08), 1.0)
            x += math.cos(a) * u * 0.18; y += math.sin(a) * u * 0.10
            size, tilt = u * rng.uniform(0.19, 0.24), rng.uniform(-0.3, 0.3)
            self._note(d, x, y, size, tilt, double=(n == 1), color=PAPER, grow=size * 0.22)   # white outline
            self._note(d, x, y, size, tilt, double=(n == 1))

    def _note(self, d, x, y, size, tilt, double=False, color=INK, grow=0.0):
        """An eighth note (or a beamed pair), head at (x, y); grow > 0 draws a fatter copy for an outline."""
        def head(cx, cy):
            pts = []
            for i in range(24):
                t = 2 * math.pi * i / 24
                px, py = (size * 0.62 + grow) * math.cos(t), (size * 0.42 + grow) * math.sin(t)
                c, sn = math.cos(-0.45 + tilt), math.sin(-0.45 + tilt)
                pts.append((cx + px * c - py * sn, cy + px * sn + py * c))
            d.polygon(pts, fill=color)
        w = max(2, int(size * 0.16 + 2 * grow))
        stem = size * 2.3
        g = grow
        if double:
            x2, y2 = x + size * 1.9 * math.cos(tilt), y + size * 1.9 * math.sin(tilt)
            for cx, cy in ((x, y), (x2, y2)):
                head(cx, cy)
                d.line([(cx + size * 0.52, cy - size * 0.1 + g), (cx + size * 0.52, cy - stem - g)], fill=color, width=w)
            bx0, by0, bx1, by1 = x + size * 0.52, y - stem, x2 + size * 0.52, y2 - stem
            d.polygon([(bx0 - g, by0 - g), (bx1 + g, by1 - g), (bx1 + g, by1 + size * 0.45 + g), (bx0 - g, by0 + size * 0.45 + g)], fill=color)
        else:
            head(x, y)
            sx = x + size * 0.52
            d.line([(sx, y - size * 0.1 + g), (sx, y - stem - g)], fill=color, width=w)
            flag = [(sx, y - stem), (sx + size * 0.55, y - stem + size * 0.55), (sx + size * 0.75, y - stem + size * 1.2),
                    (sx + size * 0.45, y - stem + size * 1.75)]
            d.line(flag, fill=color, width=w, joint="curve")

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
        rng = random.Random(stable_seed(self.spec.get("text", "")) & 0xFFFF)     # stable per line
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
        elif edge == "inked":         # a hand-inked ellipse: a slow, slight wobble
            n, p1, p2 = 120, rng.uniform(0, 6.3), rng.uniform(0, 6.3)
            for i in range(n):
                a = 2 * math.pi * i / n
                k = 1.0 + 0.014 * math.sin(3 * a + p1) + 0.009 * math.sin(5 * a + p2)
                pts.append((ox + rx * k * math.cos(a), oy + ry * k * math.sin(a)))
        elif edge == "smooth":        # a plain ellipse (the colours carry the voice)
            n = 120
            for i in range(n):
                a = 2 * math.pi * i / n
                pts.append((ox + rx * math.cos(a), oy + ry * math.sin(a)))
        else:                         # unknown edge: plain ellipse
            for i in range(120):
                a = 2 * math.pi * i / 120
                pts.append((ox + rx * math.cos(a), oy + ry * math.sin(a)))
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
        orn = self._ornament(st)
        if orn in ORNAMENTS_BEHIND:   # the parts of an ornament that sit behind the balloon
            ORNAMENTS_BEHIND[orn](self, layer, ox, oy, tip)
        if st.get("glow"):
            halo = rim.filter(ImageFilter.MaxFilter(7 * SS | 1)).filter(ImageFilter.GaussianBlur(9 * SS))
            g = Image.new("RGBA", layer.size, st["glow"])
            g.putalpha(halo.point(lambda v: int(v * st["glow"][3] / 255)))
            layer.alpha_composite(g)
        layer.paste(Image.new("RGBA", layer.size, st["border"]), (0, 0), rim)
        layer.paste(Image.new("RGBA", layer.size, st["fill"]), (0, 0), mask)
        if st.get("fill_hi"):   # a lighter core and a little grain, so the balloon reads painted, not flat
            core = Image.new("L", layer.size, 0)
            rx, ry = self.rx * SS, self.ry * SS
            ImageDraw.Draw(core).ellipse((ox - rx * 0.62, oy - ry * 0.55, ox + rx * 0.62, oy + ry * 0.55), fill=170)
            core = ImageChops.multiply(core.filter(ImageFilter.GaussianBlur(min(rx, ry) * 0.45)), mask)
            layer.paste(Image.new("RGBA", layer.size, st["fill_hi"]), (0, 0), core)
            import random as _r
            _st = _r.getstate(); _r.seed(stable_seed(self.spec.get("text", "")))
            grain = Image.effect_noise(layer.size, 40).point(lambda v: max(0, v - 128) // 6)
            _r.setstate(_st)
            layer.paste(Image.new("RGBA", layer.size, (255, 255, 255, 255)), (0, 0), ImageChops.multiply(grain, mask))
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
        return random.Random((stable_seed(self.spec.get("text", "")) + salt) & 0xFFFFFF)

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

    # -- ornaments: thin ink work round the rim, coloured from the style's orn / orn2 ------------------
    def _soft(self, layer, draw_fn, blur):
        """Draw on a scratch layer, blur it, composite (glows, smoke)."""
        fx = Image.new("RGBA", layer.size, (0, 0, 0, 0))
        draw_fn(ImageDraw.Draw(fx))
        layer.alpha_composite(fx.filter(ImageFilter.GaussianBlur(blur)))

    def _orn_lightning(self, layer, ox, oy, tip):
        """Broken arcs of hard-angled lightning hugging the rim, with outward forks: hairline-white cores."""
        st = BALLOON_STYLES[self.voice]
        rng = self._rng(1)
        bolts, n, i = [], 84, 0
        a0 = rng.uniform(0, 2 * math.pi)
        while i < n:
            run = rng.randint(8, 16)
            pts = [self._ring(ox, oy, a0 + 2 * math.pi * (i + j) / n,
                              1.05 + (0.06 if j % 2 else 0.0) + rng.uniform(-0.02, 0.03)) for j in range(run + 1)]
            bolts.append((pts, 1.0))
            for _ in range(rng.randint(1, 2)):
                j = rng.randint(1, run - 1)
                a, k, fork = a0 + 2 * math.pi * (i + j) / n, 1.06, [pts[j]]
                da = rng.choice((-1, 1)) * 0.06
                for _ in range(rng.randint(2, 4)):
                    k += rng.uniform(0.05, 0.11)
                    a += da + rng.uniform(-0.07, 0.07)
                    fork.append(self._ring(ox, oy, a, k))
                bolts.append((fork, 0.55))
            i += run + rng.randint(3, 8)
        g = st.get("glow") or st["orn"]
        self._soft(layer, lambda d: [d.line(p, fill=g[:3] + (200,), width=int(9 * SS * w)) for p, w in bolts], 4 * SS)
        d = ImageDraw.Draw(layer)
        for p, w in bolts:
            d.line(p, fill=st["orn"], width=max(2, int(3.2 * SS * w)))
            d.line(p, fill=st["orn2"], width=max(1, int(1.2 * SS * w)))

    def _orn_flowers(self, layer, ox, oy, tip):
        """A thorned bramble round the rim with slender leaves and a few small, muted wild roses.
        Drop transparent PNGs into ../ornaments/flowers/ to stamp real art in place of the drawn blossoms."""
        st = BALLOON_STYLES[self.voice]
        rng = self._rng(2)
        d = ImageDraw.Draw(layer)
        ink = tuple(max(0, c - 30) for c in st["orn"][:3]) + (255,)
        for strand, ph in ((0, 0.0), (1, 2.1)):   # two intertwined stems
            vine = [self._ring(ox, oy, 2 * math.pi * i / 180, 1.04 + 0.022 * math.sin(2 * math.pi * i / 180 * 9 + ph))
                    for i in range(181)]
            d.line(vine, fill=ink, width=int((2.4 if strand == 0 else 1.6) * SS))
        for a in self._free_angles(None, 40, rng, 0):   # thorns
            x, y = self._ring(ox, oy, a, 1.045)
            ux, uy = math.cos(a), math.sin(a)
            tx, ty = -uy, ux
            L = rng.uniform(4, 7) * SS
            d.polygon([(x - tx * 2 * SS, y - ty * 2 * SS), (x + tx * 2 * SS, y + ty * 2 * SS),
                       (x + ux * L + tx * L * 0.6, y + uy * L + ty * L * 0.6)], fill=ink)
        for a in self._free_angles(None, 18, rng, 0):   # leaves
            cx, cy = self._ring(ox, oy, a, 1.05)
            Lf, Wf = rng.uniform(16, 22) * SS, rng.uniform(4, 6) * SS
            t = a + math.pi / 2 + rng.choice((-1, 1)) * rng.uniform(0.6, 1.1)
            pts = []
            for sign in (1, -1):
                rngj = range(13) if sign == 1 else range(12, -1, -1)
                for j in rngj:
                    f = j / 12
                    u, v = Lf * (f - 0.1), sign * Wf * math.sin(math.pi * f) ** 0.8
                    pts.append((cx + u * math.cos(t) - v * math.sin(t), cy + u * math.sin(t) + v * math.cos(t)))
            d.polygon(pts, fill=st["orn"], outline=ink)
        art = sorted((Path(__file__).resolve().parent.parent / "ornaments" / "flowers").glob("*.png"))
        petal = st["orn2"]
        petal_dk = tuple(int(c * 0.62) for c in petal[:3]) + (255,)
        for a in self._free_angles(tip, max(4, int((self.rx + self.ry) / 34)), rng):
            r = rng.uniform(10, 14) * SS
            cx, cy = self._ring(ox, oy, a, 1.045)
            cx, cy = cx + math.cos(a) * r * 0.3, cy + math.sin(a) * r * 0.3
            if art:
                im = Image.open(rng.choice(art)).convert("RGBA")
                im = im.resize((int(r * 2.4), int(r * 2.4 * im.height / im.width)), Image.LANCZOS)
                im = im.rotate(rng.uniform(0, 360), expand=True, resample=Image.BICUBIC)
                layer.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
                continue
            rot = rng.uniform(0, 2 * math.pi)
            for ring_r, col in ((1.0, petal), (0.62, petal_dk)):   # an open wild rose: outer petals, inner cup
                for q in range(5):
                    t = rot + 2 * math.pi * q / 5 + (0.6 if ring_r < 1 else 0)
                    pr = r * ring_r * 0.5
                    px, py = cx + math.cos(t) * pr * 0.9, cy + math.sin(t) * pr * 0.9
                    d.ellipse((px - pr, py - pr, px + pr, py + pr), fill=col, outline=petal_dk if ring_r == 1 else None,
                              width=max(1, int(SS)))
            c = r * 0.16
            d.ellipse((cx - c, cy - c, cx + c, cy + c), fill=(70, 50, 30, 255))

    def _orn_bubbles(self, layer, ox, oy, tip):
        """Fine-lined bubbles drifting off the rim, with two thin current lines wrapping it."""
        st = BALLOON_STYLES[self.voice]
        rng = self._rng(3)
        d = ImageDraw.Draw(layer)
        for k0, ph, w in ((1.05, 0.0, 1.6), (1.09, 1.7, 1.0)):
            line = [self._ring(ox, oy, 2 * math.pi * i / 160, k0 + 0.018 * math.sin(2 * math.pi * i / 160 * 7 + ph))
                    for i in range(161)]
            d.line(line, fill=st["orn"][:3] + (180,), width=max(1, int(w * SS)))
        for a in self._free_angles(tip, 26, rng, 0.25):
            r = rng.choice((2, 3, 3, 4, 5, 6, 8)) * SS * rng.uniform(0.85, 1.15)
            k = 1.07 + rng.uniform(0, 0.10) + (0.08 * rng.random() if math.sin(a) < 0 else 0)
            cx, cy = self._ring(ox, oy, a, k)
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=st["fill_hi"][:3] + (140,), outline=st["orn"],
                      width=max(1, int(1.2 * SS)))
            d.arc((cx - r * 0.6, cy - r * 0.6, cx + r * 0.6, cy + r * 0.6), 200, 250, fill=st["orn2"],
                  width=max(1, int(1.2 * SS)))

    def _orn_drips(self, layer, ox, oy, tip):
        """Rot, behind the balloon: thick drips seeping out from under the lower rim."""
        st = BALLOON_STYLES[self.voice]
        rng = self._rng(4)
        d = ImageDraw.Draw(layer)
        rx, ry = self.rx * SS, self.ry * SS
        for a in self._free_angles(tip, 11, rng, 0.35):
            if math.sin(a) < 0.25:
                continue   # drips hang only from the lower part
            x, y = self._ring(ox, oy, a, 0.88)   # starts under the rim, so it seeps out from behind
            L = rng.uniform(0.32, 0.62) * ry
            w = rng.uniform(4, 7) * SS
            body = [(x - w, y), (x + w, y), (x + w * 0.55, y + L * 0.7), (x, y + L), (x - w * 0.55, y + L * 0.7)]
            d.polygon(body, fill=st["border"])
            b = w * 1.05
            d.ellipse((x - b, y + L - b * 1.2, x + b, y + L + b * 0.9), fill=st["border"])
            d.ellipse((x - b * 0.35, y + L - b * 0.6, x, y + L - b * 0.2), fill=st["orn2"])

    def _orn_mould(self, layer, ox, oy, tip):
        """Rot, on top of the balloon: mould blooms on the rim, spores drifting up."""
        st = BALLOON_STYLES[self.voice]
        rng = self._rng(41)
        d = ImageDraw.Draw(layer)
        for a in self._free_angles(None, 9, rng, 0):    # mould blooms on the rim
            x, y = self._ring(ox, oy, a, 1.0)
            for _ in range(5):
                rr = rng.uniform(2, 5) * SS
                jx, jy = rng.uniform(-6, 6) * SS, rng.uniform(-6, 6) * SS
                d.ellipse((x + jx - rr, y + jy - rr, x + jx + rr, y + jy + rr), fill=st["orn"][:3] + (200,))
        for a in self._free_angles(None, 18, rng, 0):   # spores drifting up and out
            if math.sin(a) > 0.2:
                continue
            x, y = self._ring(ox, oy, a, rng.uniform(1.1, 1.25))
            rr = rng.uniform(1.2, 2.6) * SS
            d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=st["orn2"][:3] + (170,))

    def _orn_smoke(self, layer, ox, oy, tip):
        """Shadow: soft smoke tendrils curling off the rim; the edge itself goes hazy."""
        st = BALLOON_STYLES[self.voice]
        rng = self._rng(5)
        def wisps(d):
            for a in self._free_angles(tip, 9, rng, 0.4):
                k, aa, side = 1.0, a, rng.choice((-1, 1))
                pts = []
                for j in range(14):
                    pts.append(self._ring(ox, oy, aa, k))
                    k += 0.022
                    aa += side * 0.035 * (1 + j / 5)
                for j in range(len(pts) - 1):
                    w = int((14 - j) * 1.3 * SS)
                    d.line([pts[j], pts[j + 1]], fill=st["orn"][:3] + (int(230 - j * 15),), width=max(1, w))
            ring = [self._ring(ox, oy, 2 * math.pi * i / 90, 1.0) for i in range(91)]
            d.line(ring, fill=st["orn"][:3] + (230,), width=int(10 * SS))
        self._soft(layer, wisps, 4 * SS)
        def highlights(d):
            for a in self._free_angles(None, 7, rng, 0):
                pts = [self._ring(ox, oy, a + j * 0.03, 1.03 + j * 0.02) for j in range(8)]
                d.line(pts, fill=st["orn2"][:3] + (120,), width=int(1.5 * SS))
        self._soft(layer, highlights, 1 * SS)

    def _orn_sparks(self, layer, ox, oy, tip):
        """Fire: embers lifting off the rim (glowing dots and short streaks drifting up and out), a few dark ash flecks."""
        st = BALLOON_STYLES[self.voice]
        rng = self._rng(6)
        def embers(d):
            for a in self._free_angles(tip, 34, rng, 0.35):
                k = 1.05 + rng.uniform(0, 0.30)
                x, y = self._ring(ox, oy, a, k)
                dx, dy = math.cos(a), math.sin(a) - 0.6                       # outward, a little rising
                n = math.hypot(dx, dy) or 1
                dx, dy = dx / n, dy / n
                ln = rng.uniform(8, 24) * SS
                r = rng.uniform(2.2, 4.6) * SS
                if rng.random() < 0.5:                                         # a tapering trail behind it
                    for j in range(3):
                        t0, t1 = j / 3, (j + 1) / 3
                        d.line([(x - dx * ln * t0, y - dy * ln * t0), (x - dx * ln * t1, y - dy * ln * t1)],
                               fill=st["orn"][:3] + (int(170 - 50 * j),), width=max(1, int(r * (1 - t0) * 0.9)))
                d.ellipse((x - r, y - r, x + r, y + r), fill=st["orn"])
        self._soft(layer, embers, 5 * SS)             # the wide glow
        rng = self._rng(6)
        self._soft(layer, embers, 1 * SS)             # the bright body
        def cores(d):
            rr = self._rng(6)
            for a in self._free_angles(tip, 34, rr, 0.35):
                k = 1.05 + rr.uniform(0, 0.30)
                x, y = self._ring(ox, oy, a, k)
                rr.uniform(8, 24); r = rr.uniform(2.2, 4.6) * SS * 0.45; rr.random()
                d.ellipse((x - r, y - r, x + r, y + r), fill=st["orn2"])
            for a in self._free_angles(tip, 9, rng, 0.35):                  # ash
                x, y = self._ring(ox, oy, a, 1.06 + rng.uniform(0, 0.25))
                r = rng.uniform(1.0, 2.4) * SS
                d.polygon([(x - r, y), (x, y - r * 0.6), (x + r, y + r * 0.3), (x - r * 0.2, y + r * 0.7)], fill=(30, 26, 24, 200))
        cores(ImageDraw.Draw(layer))

    def _orn_dial(self, layer, ox, oy, tip):
        """Time: a thin second ring like a clock face, with hour ticks and four small star points."""
        st = BALLOON_STYLES[self.voice]
        rx, ry = self.rx * SS * (1.06 if self.kind == "shout" else 1.0), self.ry * SS * (1.1 if self.kind == "shout" else 1.0)
        def glow(d):
            d.ellipse((ox - rx * 1.09, oy - ry * 1.09, ox + rx * 1.09, oy + ry * 1.09),
                      outline=(st.get("glow") or st["orn"])[:3] + (180,), width=int(6 * SS))
        self._soft(layer, glow, 4 * SS)
        d = ImageDraw.Draw(layer)
        for kk, w in ((1.08, 1.4), (1.11, 0.8)):
            d.ellipse((ox - rx * kk, oy - ry * kk, ox + rx * kk, oy + ry * kk), outline=st["orn"], width=max(1, int(w * SS)))
        for h in range(12):
            a = -math.pi / 2 + 2 * math.pi * h / 12
            long_ = h % 3 == 0
            p0 = self._ring(ox, oy, a, 1.11)
            p1 = self._ring(ox, oy, a, 1.17 if long_ else 1.14)
            d.line([p0, p1], fill=st["orn"], width=max(1, int((2.0 if long_ else 1.2) * SS)))
        for h in range(4):
            a = -math.pi / 4 + math.pi / 2 * h
            x, y = self._ring(ox, oy, a, 1.2)
            R, r = 7 * SS, 1.6 * SS
            star = []
            for q in range(8):
                t = math.pi / 4 * q
                rr = R if q % 2 == 0 else r
                star.append((x + rr * math.cos(t), y + rr * math.sin(t)))
            d.polygon(star, fill=st["orn2"])

    def _render_sfx(self, canvas, fonts):
        layer = self._sfx
        small = layer.resize((max(1, layer.width // SS), max(1, layer.height // SS)), Image.LANCZOS)
        canvas.alpha_composite(small, (int(self.cx - small.width / 2), int(self.cy - small.height / 2)))


ORNAMENTS = {"lightning": Item._orn_lightning, "flowers": Item._orn_flowers, "bubbles": Item._orn_bubbles,
             "drips": Item._orn_drips, "smoke": Item._orn_smoke, "dial": Item._orn_dial,
             "sparks": Item._orn_sparks}
ORNAMENTS_BEHIND = {"drips": Item._orn_drips}       # the drips seep out from under the rim
ORNAMENTS["drips"] = Item._orn_mould                  # the mould and spores sit on top


# ── SFX styles ────────────────────────────────────────────────────────────────────────────────
# Each SFX is drawn letter by letter so a style can grow, shake, bounce or echo the word.
# Picked from the word itself (sfx_style_for), or set per item with sfx: <style>; color: overrides the fill.
#   font: bangers | bowlby | marker     size: scale     ramp: (first, last) letter scale
#   rot / jy: per-letter random tilt (deg) / vertical jitter (x size)   bounce: sine baseline (x size)
#   fill: colour or (top, bottom) gradient   stroke / halo: (colour, px at 1x)   shadow: (dx, dy, colour)
#   echo: (copies, kind 'ring'|'offset', alpha)   glow: colour   lines: speed lines   glints: star count
SFX_STYLES = {
    "classic": {"font": "bangers", "fill": (229, 57, 53), "stroke": ((255, 255, 255), 5)},
    "impact":  {"font": "bowlby", "size": 1.1, "ramp": (0.8, 1.25), "rot": 9, "jy": 0.05,
                "fill": ((250, 246, 236), (206, 196, 180)), "stroke": ((14, 12, 12), 5), "halo": ((250, 246, 236), 3),
                "shadow": (5, 6, (150, 22, 16))},
    "metal":   {"font": "bangers", "size": 1.05, "skew": -0.18, "spacing": 0.06,
                "fill": ((255, 255, 255), (118, 132, 150)), "stroke": ((18, 22, 30), 4), "halo": ((235, 242, 250), 2),
                "glints": 3},
    "fire":    {"font": "bangers", "size": 1.15, "ramp": (0.85, 1.2), "skew": -0.12, "jy": 0.03,
                "fill": ((255, 236, 120), (232, 70, 18)), "stroke": ((90, 14, 6), 4), "glow": (255, 120, 20),
                "lines": (255, 170, 60)},
    "roar":    {"font": "bowlby", "size": 1.15, "ramp": (0.9, 1.35), "rot": 7, "jy": 0.09,
                "fill": ((176, 26, 18), (92, 10, 8)), "stroke": ((10, 8, 8), 5), "halo": ((240, 228, 212), 3),
                "echo": (2, "offset", 70)},
    "pulse":   {"font": "bowlby", "size": 0.95, "fill": ((255, 214, 120), (214, 70, 24)), "stroke": ((60, 8, 4), 4),
                "glow": (255, 110, 30), "echo": (2, "ring", 90)},
    "soft":    {"font": "marker", "size": 0.62, "bounce": 0.06, "rot": 4, "fill": (44, 40, 38),
                "stroke": ((255, 255, 255), 3)},
    "crowd":   {"font": "marker", "size": 0.95, "rot": 5, "jy": 0.05, "fill": (178, 30, 22),
                "stroke": ((12, 10, 10), 3), "halo": ((240, 230, 214), 2), "echo": (2, "offset", 60)},
    "laugh":   {"font": "bangers", "size": 0.95, "bounce": 0.16, "rot": 10, "ramp": (1.05, 0.85),
                "fill": (250, 240, 214), "stroke": ((24, 20, 18), 5)},
    "wood":    {"font": "bangers", "size": 1.0, "rot": 6, "jy": 0.04, "fill": ((236, 204, 150), (176, 124, 70)),
                "stroke": ((52, 30, 14), 5)},
    "breath":  {"font": "marker", "size": 1.0, "ramp": (1.0, 0.8), "spacing": 0.08, "jy": 0.03,
                "fill": (236, 232, 226), "stroke": ((40, 38, 36), 2), "echo": (3, "offset", 80)},
    "whoosh":  {"font": "bangers", "size": 1.0, "skew": -0.35, "ramp": (0.75, 1.1), "fill": (236, 238, 242),
                "stroke": ((40, 44, 52), 3), "lines": (220, 224, 232)},
}
SFX_FONT_FILES = {"bowlby": "BowlbyOneSC-Regular.ttf", "marker": "PermanentMarker-Regular.ttf"}
SFX_RULES = [   # (regex on the word, style); the first match wins
    (r"^thum", "pulse"), (r"[a-z]", "soft"),
    (r"RIP$|RRIP", "impact"), (r"BAWK|SQUAWK|CLUCK|HONK", "laugh"),
    (r"SHING|CLANG|KLAN|TING|SCHING", "metal"),
    (r"FWOO|FOOM|WHOOM", "fire"),
    (r"^WH[FI]|SWISH|FWIP|WHOOSH|^SHF", "whoosh"),
    (r"^HH+|GASP|^HUH", "breath"),
    (r"GRA+|RRR|WAA|HOOO|ROAR", "roar"),
    (r"^(HA|HAH|HEH)\b", "laugh"),
    (r"KRA|BOOM|KOOM|CRASH|BANG|THUD|RIP", "impact"),
    (r"TAK|THOK|TOK|KNOCK|CLACK", "wood"),
    (r"!", "crowd"),
]


def sfx_style_for(spec):
    import re
    if spec.get("sfx") in SFX_STYLES:
        return spec["sfx"]
    text = spec.get("text", "")
    for pat, style in SFX_RULES:
        if re.search(pat, text if pat in (r"[a-z]", r"^thum") else text.upper(), re.I if pat == r"^thum" else 0):
            return style
    return "classic"


def _rgba(c, a=255):
    if isinstance(c, str):
        c = ImageColor.getrgb(c)
    return tuple(c[:3]) + (a,)


def sfx_layer(item, fonts):
    """Draw an SFX word letter by letter at SS scale; returns the RGBA layer (unrotated by angle)."""
    import random
    spec = item.spec
    st = dict(SFX_STYLES[sfx_style_for(spec)])
    if spec.get("color"):
        st["fill"] = spec["color"]
    rng = random.Random(stable_seed(spec.get("text", "")) & 0xFFFFFF)
    fname = SFX_FONT_FILES.get(st["font"])
    path = str(FONT_DIR / fname) if fname and (FONT_DIR / fname).exists() else fonts.paths["sfx"]
    base = item.fsize * st.get("size", 1.0) * SS
    if spec.get("text", "").islower() and st["font"] != "marker":
        base *= 0.65          # a lowercase word in a loud style is the quiet version of it (thum. vs THUM.)
    sw = int(st["stroke"][1] * SS) if st.get("stroke") else 0
    hw = int(st["halo"][1] * SS) if st.get("halo") else 0
    pad = sw + hw + int(base * 0.25)
    lines = item.lines
    n_total = max(1, sum(len(l) for l in lines) - 1)
    glyphs, k = [], 0      # (img, x_center, baseline_y)
    y = 0
    widths = []
    for line in lines:
        x, row = 0.0, []
        for c in line:
            r0, r1 = st.get("ramp", (1, 1))
            sc = r0 + (r1 - r0) * (k / n_total)
            k += 1
            font = ImageFont.truetype(path, max(8, int(base * sc)))
            adv = font.getlength(c)
            if c == " ":
                x += adv
                continue
            asc, desc = font.getmetrics()
            W, H = int(adv + 2 * pad), int(asc + desc + 2 * pad)
            g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            gd = ImageDraw.Draw(g)
            org = (W / 2, pad + asc)
            if hw:
                gd.text(org, c, font=font, anchor="ms", fill=_rgba(st["halo"][0]), stroke_width=sw + hw,
                        stroke_fill=_rgba(st["halo"][0]))
            if sw:
                gd.text(org, c, font=font, anchor="ms", fill=_rgba(st["stroke"][0]), stroke_width=sw,
                        stroke_fill=_rgba(st["stroke"][0]))
            m = Image.new("L", (W, H), 0)
            ImageDraw.Draw(m).text(org, c, font=font, anchor="ms", fill=255)
            f = st["fill"]
            if isinstance(f, tuple) and len(f) == 2 and isinstance(f[0], tuple):    # vertical gradient
                top, bot = f
                grad = Image.new("RGBA", (1, H))
                for yy in range(H):
                    t = min(1, max(0, (yy - pad) / max(1, asc + desc * 0.3)))
                    grad.putpixel((0, yy), tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)) + (255,))
                g.paste(grad.resize((W, H)), (0, 0), m)
            else:
                g.paste(Image.new("RGBA", (W, H), _rgba(f)), (0, 0), m)
            if st.get("rot"):
                g = g.rotate(rng.uniform(-st["rot"], st["rot"]), expand=True, resample=Image.BICUBIC)
            jy = rng.uniform(-1, 1) * st.get("jy", 0) * base + math.sin(k * 1.3) * st.get("bounce", 0) * base
            row.append((g, x + adv / 2, jy, asc))
            x += adv + st.get("spacing", 0) * base
        widths.append(x)
        glyphs.append((row, y))
        y += base * 1.05
    Wt = int(max(widths or [1]) + 2 * pad + base * 0.6)
    Ht = int(y + 2 * pad + base * 0.4)
    word = Image.new("RGBA", (Wt, Ht), (0, 0, 0, 0))
    for (row, ly), lw in zip(glyphs, widths):
        off = (Wt - lw) / 2
        for g, xc, jy, asc in row:
            bx = off + xc
            by = pad + base * 0.2 + ly + base * 0.85 + jy
            word.alpha_composite(g, (int(bx - g.width / 2), int(by - g.height / 2 - base * 0.3)))
    # effects behind the word
    out = Image.new("RGBA", (int(Wt * 1.5), int(Ht * 1.6)), (0, 0, 0, 0))
    cx0, cy0 = (out.width - Wt) // 2, (out.height - Ht) // 2
    alpha = word.getchannel("A")
    if st.get("lines"):          # speed lines trailing from the left
        ld = ImageDraw.Draw(out)
        for i in range(9):
            yy = cy0 + Ht * rng.uniform(0.25, 0.8)
            x1 = cx0 + Wt * rng.uniform(0.05, 0.3)
            x0 = x1 - Wt * rng.uniform(0.25, 0.5)
            ld.line([(x0, yy), (x1, yy)], fill=_rgba(st["lines"], 200), width=max(2, int(rng.uniform(1.5, 4) * SS)))
    if st.get("glow"):
        gl = Image.new("RGBA", out.size, (0, 0, 0, 0))
        gl.paste(Image.new("RGBA", word.size, _rgba(st["glow"], 220)), (cx0, cy0), alpha)
        out.alpha_composite(gl.filter(ImageFilter.GaussianBlur(base * 0.18)))
    if st.get("echo"):
        n, kind, a = st["echo"]
        for i in range(n, 0, -1):
            if kind == "ring":       # the word repeated larger and fainter, like a beat spreading out
                s = 1 + 0.14 * i
                e = word.resize((int(Wt * s), int(Ht * s)), Image.LANCZOS)
                ex, ey = (out.width - e.width) // 2, (out.height - e.height) // 2
            else:                    # the word repeated offset, like many voices
                e = word.rotate(rng.uniform(-4, 4), resample=Image.BICUBIC)
                ex, ey = cx0 + int(rng.uniform(-0.08, 0.08) * Wt), cy0 + int(rng.uniform(-0.25, 0.25) * Ht)
            ea = e.getchannel("A").point(lambda v: v * a // 255 // i)
            e.putalpha(ea)
            out.alpha_composite(e, (ex, ey))
    if st.get("shadow"):
        dx, dy, col = st["shadow"]
        sh = Image.new("RGBA", word.size, _rgba(col))
        sh.putalpha(alpha)
        out.alpha_composite(sh, (cx0 + int(dx * SS), cy0 + int(dy * SS)))
    out.alpha_composite(word, (cx0, cy0))
    if st.get("glints"):         # little four-point stars catching the light
        gd = ImageDraw.Draw(out)
        for _ in range(st["glints"]):
            gx, gy = cx0 + Wt * rng.uniform(0.15, 0.85), cy0 + Ht * rng.uniform(0.2, 0.45)
            R, r = base * 0.22, base * 0.035
            gd.polygon([(gx + (R if q % 2 == 0 else r) * math.cos(math.pi / 4 * q),
                         gy + (R if q % 2 == 0 else r) * math.sin(math.pi / 4 * q)) for q in range(8)],
                       fill=(255, 255, 255, 255))
    if st.get("skew"):
        sk = st["skew"]
        w2 = int(out.width + abs(sk) * out.height)
        out = out.transform((w2, out.height), Image.AFFINE,
                            (1, sk, -abs(sk) * out.height if sk < 0 else 0, 0, 1, 0), resample=Image.BICUBIC)
    bbox = out.getbbox()
    return out.crop(bbox) if bbox else out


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


class Cache:
    """A small thread-safe last-used cache. Off (size 0) on the command line; the editor turns it on,
    so moving a balloon doesn't decode and resize the same art again."""

    def __init__(self):
        self.size, self.data, self.lock = 0, OrderedDict(), threading.Lock()

    def get(self, key, make):
        if not self.size:
            return make()
        with self.lock:
            if key in self.data:
                self.data.move_to_end(key)
                return self.data[key]
        value = make()
        with self.lock:
            self.data[key] = value
            while len(self.data) > self.size:
                self.data.popitem(last=False)
        return value


FRAMED = Cache()      # finished frames: art cropped, resized and bordered


def stamp(path):
    st = Path(path).stat()
    return str(path), st.st_mtime_ns, st.st_size


def framed(art, art_path, w, h, panel, frame):
    key = (stamp(art_path), int(w), int(h), frame,
           repr([panel.get(k) for k in ("mirror", "focus", "zoom", "tilt")]))

    def make():
        img = art
        if panel.get("mirror"):
            img = art.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        return frame_panel(img, w, h, panel, frame)
    return FRAMED.get(key, make).copy()


def cover(img, w, h, focus, zoom=1.0):
    """Crop to the w:h aspect around focus (fractions), then resize: like CSS object-fit: cover.
    zoom > 1 crops tighter, so the focus can pan on both axes."""
    fx, fy = focus
    scale = max(w / img.width, h / img.height) * max(1.0, float(zoom or 1))
    cw, ch = w / scale, h / scale
    x0 = min(max(fx * img.width - cw / 2, 0), img.width - cw)
    y0 = min(max(fy * img.height - ch / 2, 0), img.height - ch)
    return img.crop((round(x0), round(y0), round(x0 + cw), round(y0 + ch))).resize((int(w), int(h)), Image.LANCZOS)


def frame_panel(art, w, h, panel, frame):
    """The art cropped into its frame: border, optional tilted (parallelogram) edges, inset sticker look."""
    w, h = int(w), int(h)
    img = cover(art.convert("RGBA"), w, h, panel.get("focus", (0.5, 0.5)), panel.get("zoom", 1))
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
    elif it.kind in ("speech", "shout", "whisper", "song"):
        it.target = (it.cx + (40 if side == "left" else -40 if side == "right" else 0),
                     it.cy - it.h if vert == "bottom" else it.cy + it.h)   # tails point into the panel


def place_inner(items, rect, panel, notes, strip_w=None, info=None, others=(), placed_items=(),
                bible=None, script_auto=False):
    """Balloons inside one panel, in reading order, strictly top to bottom. Elements pinned
    with at: go exactly there first; automatic ones (autoplace) and fixed pos: ones follow in order.
    Returns how far automatic (or, with auto placement, dragged) balloons spill below the panel (the next gap grows by that much)."""
    import autoplace
    taken, last_top, prev, spill = [], None, None, 0.0
    w, h = rect[2] - rect[0], rect[3] - rect[1]
    pinned = [it for it in items if it.spec.get("at") and not (AUTO == "all" and is_auto(it))]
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
        # dragged below the panel: the gap to the next panel grows to make room (parts placed by
        # hand, auto_place: false, keep their gutters as they are)
        if script_auto and it.kind != "sfx" and not it.spec.get("break"):
            spill = max(spill, it.rect[3] - rect[3])
    for n, it in enumerate(items):
        if it in pinned:
            # a dragged balloon keeps its place in the reading order: the balloons after it in the
            # list stay below it, the ones before it stay above it (see the limit below)
            if it.kind != "sfx":
                last_top, prev = it.rect[1], it
            continue
        nxt = next((o for o in items[n + 1:] if o in pinned and o.kind != "sfx"), None)
        if strip_w and info is not None and is_auto(it, script_auto):
            if info.wmap is None and not info.boxes and not getattr(place_inner, "_warned", {}).get(panel["id"]):
                place_inner.__dict__.setdefault("_warned", {})[panel["id"]] = True
                notes.append(f"{panel['id']}: no keep-clear map yet (run keepclear COMIC PART); placed by reading order only")
            face = None if it.spec.get("to") else autoplace.speaker_face(panel, it.spec.get("speaker"), info, bible or {})
            it.auto_target = autoplace.mouth(info, face) if face else None
            it.other_mouths = [autoplace.mouth(info, f) for f in (info.faces or []) if f is not face] if face else []
            if it.spec.get("to"):     # a tail target set by hand: score distance to it, keep away from other faces
                w_, h_ = rect[2] - rect[0], rect[3] - rect[1]
                tx, ty = rect[0] + it.spec["to"][0] * w_, rect[1] + it.spec["to"][1] * h_
                it.auto_target = (tx, ty)
                it.other_mouths = [m for f in (info.faces or []) for m in [autoplace.mouth(info, f)]
                                   if math.hypot(m[0] - tx, m[1] - ty) > 0.12 * w_]
            if it.kind in ("speech", "shout", "whisper", "song") and not face and not it.spec.get("to") \
                    and it.spec.get("speaker") not in (None, "offpanel") and info.faces:
                notes.append(f"{panel['id']}: couldn't tell which face is {it.spec.get('speaker')}'s; "
                             f"tail guessed (drag its tip to set to:)")
            # stay above the next dragged balloon in the list; if nothing fits there, place it anyway
            limit = nxt.rect[1] - 0.45 * it.h + it.h if nxt is not None else 1e9
            obstacles = taken + list(placed_items)
            fits = autoplace.place(it, info, others, obstacles, prev, strip_w, MARGIN, limit) is not None
            if not fits and nxt is not None:
                fits = autoplace.place(it, info, others, obstacles, prev, strip_w, MARGIN, 1e9) is not None
                if fits:
                    notes.append(f"{panel['id']}: no room for \"{it.spec.get('text', '')[:24]}\" above the "
                                 f"balloon dragged after it; it went below (drag that one lower)")
            if fits:
                side = "left" if it.cx < (rect[0] + rect[2]) / 2 else "right"
                vert = "bottom" if it.cy > rect[1] + 0.6 * (rect[3] - rect[1]) else "top"
                if it.spec.get("to") or not getattr(it, "auto_target", None):
                    aim_tail(it, rect, side, vert)
                spill = max(spill, it.rect[3] - rect[3])
                taken.append(it)
                last_top, prev = it.rect[1], it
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
            it.cy = max(it.cy, last_top + it.h / 2 + 0.45 * prev.h)
        while any(overlaps(it.rect, o.rect) for o in taken):
            it.cy += 6
        if it.rect[3] > rect[3] + 10 and not it.spec.get("break"):
            notes.append(f"{panel['id']}: balloons overflow the panel bottom; trim text, use a taller "
                         f"frame, or move some to pos: above/below")
        aim_tail(it, rect, side, vert)
        taken.append(it)
        last_top, prev = it.rect[1], it
    return max(0.0, spill)


AUTO = False    # letter.py --auto: place every unpinned balloon automatically, ignoring pos:
BIBLES = {}

def load_bible(comic):
    key = str(comic)
    if key not in BIBLES:
        f = Path(comic) / "bible.yaml"
        BIBLES[key] = (yaml.safe_load(f.read_text(encoding="utf-8")) or {}) if f.exists() else {}
    return BIBLES[key]


def is_auto(it, script_auto=False):
    if it.kind not in ("speech", "shout", "whisper", "song", "thought", "narration"):
        return False
    if it.spec.get("at"):
        return AUTO == "all"
    pos = it.spec.get("pos")
    if pos and str(pos).startswith(("above", "below")):
        return False
    return pos == "auto" or AUTO or (pos is None and script_auto)


VOICES = {}     # comic dir -> {character id: balloon style}, from bible.yaml


def load_voices(comic):
    key = str(comic)
    if key not in VOICES:
        f = Path(comic) / "bible.yaml"
        chars = (yaml.safe_load(f.read_text(encoding="utf-8")) or {}).get("characters") or {} if f.exists() else {}
        VOICES[key] = {cid: c["balloon"] for cid, c in chars.items() if isinstance(c, dict) and c.get("balloon")}
    return VOICES[key]


def layout(comic, part, script, fonts, W):
    import autoplace
    load_voices(comic)
    bible = load_bible(comic)
    script_auto = bool(script.get("auto_place", True))   # on unless a part opts out
    notes, placed, all_items = [], [], []
    all_rects = []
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
            img = framed(art, art.filename, w, h, panel, f) if art else placeholder(w, h, panel["id"])
            if not art and f != "bleed":
                ImageDraw.Draw(img).rectangle((0, 0, img.width - 1, img.height - 1), outline=INK, width=BORDER)
            img.pid = panel["id"]          # lets the editor find this panel in a context render
            placed.append((yy, img, int(x)))
            rects[panel["id"]] = (x, yy, x + w, yy + h)
        for it, owner in gutter:
            if it.spec.get("to"):
                o = owner or rects[row[0]["id"]]
                it.target = (o[0] + it.spec["to"][0] * (o[2] - o[0]), o[1] + it.spec["to"][1] * (o[3] - o[1]))
        all_rects += list(rects.values())
        spill = 0.0
        for panel, f, art, *_ in boxes:
            inner = [it for it in items_by_panel[panel["id"]] if not it.pos.startswith(("above", "below"))]
            rect = rects[panel["id"]]
            info = autoplace.PanelInfo(comic, getattr(art, "filename", None), art.size if art else (1, 1),
                                       rect, panel.get("focus", (0.5, 0.5)), panel.get("clear"),
                                       mirror=bool(panel.get("mirror")), zoom=panel.get("zoom", 1)) if art else \
                autoplace.PanelInfo(comic, None, (1, 1), rect, (0.5, 0.5), panel.get("clear"))
            others = [r for r in all_rects if r != rect]
            spill = max(spill, place_inner(inner, rect, panel, notes, W, info, others, all_items, bible, script_auto))
            all_items += inner
        all_items += [it for it, _ in gutter]
        prev_below = [(it, rects[p["id"]]) for p, *_ in boxes for it in items_by_panel[p["id"]]
                      if it.pos.startswith("below")]
        last_bottom = top + row_h
        y = max(y + g, last_bottom + (spill + GAP if spill > 0 else 0))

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
    for it in reversed(items):      # the first balloon in the script is drawn on top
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
    ap.add_argument("--auto", nargs="?", const="free", choices=["free", "all"],
                    help="place balloons automatically, ignoring pos: (every undragged one); "
                         "'--auto all' also re-places dragged (at:) ones, for comparing; the script isn't changed")
    a = ap.parse_args()
    global AUTO
    AUTO = a.auto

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
