#!/usr/bin/env python3
"""Validate a comic part against its bible + continuity ledger, and assemble
the image prompts.

Prompts are *built* here from structured fields rather than hand-written, so
character lock strings, the art style, the interior/exterior tag and the
world-state constraints are always present verbatim. Hand-written prompts are
exactly where race swaps and "the lights came back on" creep in.

Usage:
  check_script.py COMIC_DIR PART            # validate, print report
  check_script.py COMIC_DIR PART --write    # validate + write parts/part-NN.prompts.md
  check_script.py COMIC_DIR PART --show p04 # print the assembled prompt for one panel
  check_script.py COMIC_DIR PART --approve mara:2   # after reviewing refsheets/mara-v2.png

Reference sheets: every distinct look of a character (heritage, identity, hair, outfit,
plus ledger attrs like injuries) gets a versioned turnaround sheet in refsheets.yaml.
--write emits parts/part-NN.sheets.md while any sheet the part needs is missing or
unapproved, and only emits the panel prompts (with per-panel attachments) after that.

COMIC_DIR holds bible.yaml, state.yaml and parts/part-NN.yaml.
Exit code 1 if any ERROR was found (prompts are not written in that case).
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import camera as cam  # noqa: E402

# Words that, shortly before a forbidden term, mean it is absent/off
# ("dead fluorescent tubes", "no electric light", "unlit streetlights").
NEGATORS = r"(?:no|not|without|dead|dark|unlit|off|broken|smashed|lifeless|powerless|blacked-out)"

SETTING_TAGS = {
    "interior": "INTERIOR scene, indoors",
    "exterior": "EXTERIOR scene, outdoors",
}
# Phrases in authored fields that contradict the location's setting.
SETTING_CONFLICTS = {
    "interior": ["outdoors", "outside in", "open sky", "in the street", "on the street",
                 "under the sky", "in the open air"],
    "exterior": ["indoors", "inside the room", "inside the house", "ceiling", "living room",
                 "bedroom", "corridor", "hallway"],
}
# Ethnicity/skin words that must live only in `heritage`, never in `identity`.
SKIN_WORDS = [" skin", "skinned", "complexion", "caucasian", "asian",
              "african", "latina", "latino", "hispanic", "european", "indian", "arab"]
NARRATION_BUDGET = 10     # narration words a panel, averaged over the part (lettering guide)
HARD_SETTING_WORDS = {"outdoors", "indoors", "open sky", "inside the room", "in the street"}
# Medium/style words that cause art-style drift if they appear per panel.
STYLE_WORDS = ["photorealistic", "hyperrealistic", "realistic style", "3d render", "cgi",
               "unreal engine", "oil painting", "watercolor", "watercolour", "pixel art", "chibi",
               "painterly", "in the style of", "anime style", "manga style", "cartoon style",
               "pencil sketch", "cinematic still"]
SIMILE = re.compile(r"\b(?:like an?|as if|as though|as an? \w+ (?!as\b)\w+s)\b", re.I)
TEXT_LEAK = ["speech bubble", "word balloon", "caption", "sign that reads", "text that says",
             "written on", "says \"", "saying \""]


def load(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def norm(v):
    """YAML 1.1 reads unquoted on/off/yes/no as booleans; treat them as on/off."""
    if isinstance(v, bool):
        return "on" if v else "off"
    return None if v is None else str(v)


def panel_key(part, pid):
    m = re.fullmatch(r"p(\d+)", str(pid))
    if not m:
        raise ValueError(f"panel id {pid!r} must look like p01")
    return (int(part), int(m.group(1)))


def map_now(lid, loc, state):
    """The location's map with the landmarks the ledger has removed by now (`<loc>.landmarks_gone:
    [barricade, smoke]`): a battle's wagons and smoke stay on the map for the night they burned and
    are gone from the cameras a year later."""
    gone = set((state or {}).get(f"{lid}.landmarks_gone") or [])
    if not gone:
        return loc["map"]
    m = dict(loc["map"])
    m["landmarks"] = {k: v for k, v in loc["map"]["landmarks"].items() if k not in gone}
    return m


def parse_at(at):
    m = re.fullmatch(r"(\d+)/p(\d+)", str(at).strip())
    if not m:
        raise ValueError(f"ledger 'at' {at!r} must look like 3/p12")
    return (int(m.group(1)), int(m.group(2)))


def state_at(ledger, key):
    """World state in force at panel `key` (events at or before it applied in order)."""
    state = dict(ledger.get("initial") or {})
    events = sorted(ledger.get("events") or [], key=lambda e: parse_at(e["at"]))
    for ev in events:
        if parse_at(ev["at"]) <= key:
            state.update(ev.get("set") or {})
    return state


def scenes_in_force(panels):
    """{panel id: what is going on there}. A panel's `scene:` holds for every later panel at the same
    location, so a cutaway to another place doesn't lose it. A new `scene:`, `scene: none` or a
    `scene_break: true` ends it. Each panel is drawn alone: without this a close-up in the middle of a
    fight is drawn as a man standing about."""
    now, out = {}, {}
    for p in panels or []:
        if p.get("scene_break"):
            now = {}
        loc = p.get("location")
        if "scene" in p:
            s = str(p["scene"] or "").strip()
            now[loc] = "" if s.lower() == "none" else s
        out[p.get("id")] = now.get(loc, "")
    return out


def present_in_force(panels):
    """{panel id: {character: {at, pose}}}: who is standing about at that place, carried like `scene:`.
    A `present:` entry adds or moves someone; `name: null` takes them out."""
    now, out = {}, {}
    for p in panels or []:
        if p.get("scene_break"):
            now = {}
        loc = p.get("location")
        for who, v in (p.get("present") or {}).items():
            here = now.setdefault(loc, {})
            if v is None:
                here.pop(who, None)
            else:
                here[who] = {**here.get(who, {}), **v}
        out[p.get("id")] = {k: dict(v) for k, v in now.get(loc, {}).items()}
    return out


def add_bystanders(panel, here, loc, state):
    """The panel with everyone `present` whom its camera would see added to its characters."""
    if not here:
        return panel
    chars, pose = list(panel.get("characters") or []), dict(panel.get("pose") or {})
    places = dict(panel.get("positions") or {})
    for who in chars:                       # a listed character's own pose and position win
        if who in here and panel.get("camera"):
            places.setdefault(who, here[who]["at"])
    added = []
    if panel.get("camera") and loc.get("map") and not is_close(panel):
        rest = {w: v for w, v in here.items() if w not in chars and w not in (panel.get("unseen") or [])}
        seen = cam.analyse(map_now(panel["location"], loc, state), panel["camera"], {w: v["at"] for w, v in rest.items()})
        for who, _, _, off in seen["placed"]:
            if not off:
                added.append(who)
                chars.append(who)
                places[who] = rest[who]["at"]
                pose[who] = "in the background, " + str(rest[who].get("pose") or "watching")
    out = {**panel, "characters": chars, "pose": pose}
    if places:
        out["positions"] = places
    if added:
        out["bystanders"] = added
    return out


def find_unnegated(text, term):
    """True if `term` occurs in text without a negator in the 3 words before it."""
    for m in re.finditer(r"\b" + re.escape(term) + r"\b", text, re.I):
        before = text[max(0, m.start() - 40):m.start()]
        words = re.findall(r"[\w-]+", before)[-3:]
        if not any(re.fullmatch(NEGATORS, w, re.I) for w in words):
            return True
    return False


def heritage_of(bible, char):
    """Ethnicity/skin tone: shared by the family unless the character opts out with a reason."""
    if char.get("heritage"):
        return char["heritage"]
    fam = (bible.get("families") or {}).get(char.get("family") or "")
    return fam.get("heritage") if fam else None


def outfit_text(outfit, facing):
    """An outfit is a string, or a dict with base/front/back/details so prints, logos and
    badges are pinned to the side they're actually on."""
    if not isinstance(outfit, dict):
        return f"wearing {outfit}"
    parts = [f"wearing {outfit['base']}"] if outfit.get("base") else []
    if facing == "back":
        parts.append(f"seen from behind: {outfit.get('back', 'plain back, no prints or logos on the back')}")
    elif outfit.get("front"):
        parts.append(f"{'side view, ' if facing == 'side' else ''}front: {outfit['front']}")
    if outfit.get("details"):
        parts.append(outfit["details"])
    return "; ".join(parts)


# Generation shape per manhwa frame (letter.py crops to the exact frame).
FRAME_ASPECT = {"wide": "wide", "tall": "tall", "inset": "square", "half": "portrait",
                "full": "portrait", "bleed": "tall"}
LOOK_KEYS = ("outfit", "hair")   # attrs with a dedicated bible field; others come only from the ledger
# Ledger attrs that go into the panel prompt but are not part of the look: handing someone a
# hammer shouldn't demand a new reference sheet.
PROP_KEYS = ("holding", "carrying")


def prop_ids(v):
    """A holding/carrying value: one prop id, a list of them, or empty."""
    if not v:
        return []
    return [v] if isinstance(v, str) else list(v)


def prop_desc(bible, pid):
    return str((bible.get("props") or {})[pid]["description"]).strip()


def prop_look(bible, pid):
    """A prop's sheet look. `sheet_layout` replaces the generic front/side/back/top layout for a prop
    those views confuse (a row of stalls came back as cutaways and bare boxes, rebirth 11 pens)."""
    look = {"object": prop_desc(bible, pid)}
    lay = (bible.get("props") or {})[pid].get("sheet_layout")
    if lay:
        look["sheet_layout"] = str(lay).strip()
    return look


def look_of(cid, char, state, bible):
    """Everything that defines how a character looks right now. A reference sheet is
    drawn for each distinct look; any change here needs a new sheet version."""
    # the ledger can replace the identity from a panel on (<char>.identity), e.g. a youth grown into a man
    look = {"heritage": heritage_of(bible, char),
            "identity": str(state.get(f"{cid}.identity") or char.get("identity", "")).strip()}
    for k in LOOK_KEYS:
        v = state.get(f"{cid}.{k}") or char.get(k)    # '' clears a ledger change back to the bible's look
        if v:
            look[k] = v
    for k, v in sorted(state.items()):
        attr = k.split(".", 1)[1] if k.startswith(cid + ".") else None
        if attr and attr not in LOOK_KEYS + PROP_KEYS + ("identity",) and v:
            look[attr] = v
    if char.get("sheet_layout"):    # a sheet that can't be three standing views (a baby, a beast)
        look["sheet_layout"] = str(char["sheet_layout"]).strip()
    return {k: v for k, v in look.items() if v}


def look_hash(look):
    return hashlib.sha1(yaml.safe_dump(look, sort_keys=True).encode()).hexdigest()[:10]


def identity_line(look):
    ident = look["identity"]
    if look.get("heritage"):
        # "Mara: woman, late 20s" -> "Mara: Nigerian, deep brown skin, woman, late 20s"
        name, sep, rest = ident.partition(":")
        ident = f"{name}: {look['heritage']}, {rest.strip()}" if sep else f"{look['heritage']}, {ident}"
    return ident


def character_string(cid, char, state, bible, facing="front"):
    look = look_of(cid, char, state, bible)
    parts = [identity_line(look)]
    if look.get("hair"):
        parts.append(f"hair: {look['hair']}")
    if look.get("outfit"):
        parts.append(outfit_text(look["outfit"], facing))
    if facing == "back":
        parts.append("facing away from the viewer")
    for k, v in look.items():
        if k not in ("heritage", "identity", "sheet_layout") + LOOK_KEYS:
            parts.append(f"{k}: {v}")
    for k in PROP_KEYS:
        ids = prop_ids(state.get(f"{cid}.{k}"))
        if ids:
            parts.append(f"{k} " + " and ".join(prop_desc(bible, i) for i in ids))
    return "; ".join(parts)


def location_look(lid, loc, state):
    """How a location looks right now: its description and fixed layout, plus ledger
    changes keyed <location>.<attr> (a door broken in, a fire). Versioned like a character."""
    look = {"place": str(loc["description"]).strip()}
    if loc.get("layout"):
        look["layout"] = str(loc["layout"]).strip()
    if loc.get("sheet_layout"):   # replaces the generic three views (an inside-a-pen sheet came back as views from outside)
        look["sheet_layout"] = str(loc["sheet_layout"]).strip()
    for k, v in sorted(state.items()):
        if k.startswith(lid + ".") and v and k != f"{lid}.landmarks_gone":   # map-only, see map_now
            look[k.split(".", 1)[1]] = v
    return look


def location_text(lid, loc, state, with_layout=True):
    look = location_look(lid, loc, state)
    out = look["place"]
    if look.get("layout") and with_layout:
        out += f". Fixed layout: {look['layout']}"
    for k, v in look.items():
        if k not in ("place", "layout", "sheet_layout"):
            out += f". {k.capitalize()}: {v}"
    return out


def constraint_for(bible, state):
    """Yield (key, value, rule) for every constraint matching the current state."""
    for key, by_value in (bible.get("constraints") or {}).items():
        val = norm(state.get(key))
        rules = {norm(k): v for k, v in (by_value or {}).items()}
        rule = rules.get(val) if val is not None else None
        if rule:
            yield key, val, rule


# Shots a whole-place sheet only hurts: tight framing, or a cramped vantage point under something.
CLOSE_SHOT = re.compile(r"close|insert|detail|macro|point-of-view|beneath|from under", re.I)


TIGHT_SHOT = re.compile(r"close|insert|detail|macro", re.I)


# Action staging (references/action-staging.md). A frozen moment of contact looks static, so an action
# panel says which instant it shows; the generator follows framing, world reactions and light well, but
# ignores camera roll in degrees (use the panel's tilt:) and vague words like "dynamic".
BEATS = {
    "windup": "Timing: the instant BEFORE the blow: weight loaded, everything drawn back and coiled to the "
              "limit; nothing has been hit yet",
    "impact": "Timing: the moment of impact, shown through what reacts to it",
    "aftermath": "Timing: a split second AFTER the blow: the follow-through at the end of its arc, bodies still "
                 "sliding or falling, debris and dust still hanging in the air",
}
FLOWS = {"gather": "drawn inward from all around into", "strike": "pouring outward from", "hold": "barely leaking from"}
VAGUE_ACTION = re.compile(r"\b(dynamic|epic|cinematic|intense action|action-packed|dramatic pose)\b", re.I)
DEGREE_TILT = re.compile(r"\b(tilt\w*|dutch|canted|rolled)\b[^.;]*\b\d+\s*(degrees|°)", re.I)


def staging_lines(bible, panel):
    """Prompt sentences from beat / foreground / react / blur (they follow the composition)."""
    out = []
    beat = panel.get("beat")
    if beat in BEATS:
        line = BEATS[beat]
        if beat == "impact" and panel.get("react"):
            line += ": " + ", ".join(str(r) for r in panel["react"])
        out.append(line)
    elif panel.get("react"):
        out.append("The world reacts: " + ", ".join(str(r) for r in panel["react"]))
    if panel.get("foreground"):
        out.append(f"Foreshortening: right at the lens, filling the foreground and sharply foreshortened: "
                   f"{str(panel['foreground']).strip()}, huge; everything else is much smaller behind it")
    if panel.get("blur"):
        out.append(f"Motion: directional motion blur on {str(panel['blur']).strip()}; faces, eyes, hands and "
                   f"blades stay razor sharp")
    if panel.get("splash"):
        out.append("Splash panel, the peak of the chapter: one figure dominant, one strong light source carving "
                   "the forms out of deep darkness, rich weather and drifting particles, every surface fully "
                   "rendered; held strictly to the house style")
    return out


def fx_lines(bible, panel):
    """Power effects: whose power (bible powers:), from where, which way, and what it lights."""
    out = []
    powers = bible.get("powers") or {}
    for fx in panel.get("fx") or []:
        pw = powers.get(fx.get("power"), {})
        look = str(pw.get("look", fx.get("power", "light"))).strip()
        src = str(fx.get("from", "the body")).strip()
        flow = FLOWS.get(fx.get("flow", "strike"), FLOWS["strike"])
        line = f"Power: {look}, {flow} {src}"
        if fx.get("to"):
            line += (f", then on into {str(fx['to']).strip()}" if fx.get("flow") == "gather"
                     else f" toward {str(fx['to']).strip()}")
        if fx.get("shape"):
            line += f", {str(fx['shape']).strip()}"
        line += ("; jagged and uneven, never a smooth even halo; built in layers: a white-hot core, the coloured "
                 "light around it, a soft glow, and sparks or particles thrown along its direction; it is the "
                 "key light, lighting the nearest faces and bodies from its side, and it never covers a face")
        out.append(line)
    return out


def is_close(panel):
    return bool(CLOSE_SHOT.search(str(panel.get("shot") or "")))


def build_prompt(bible, panel, state, refs=(), style_ref=None):
    loc = bible["locations"][panel["location"]]
    chars = panel.get("characters") or []
    # `injury: {wren: ''}` on a panel: only what shows in this frame. The ledger's wound goes in every prompt
    # otherwise, and the model puts it on whatever skin it can see (rebirth 40: palm stitches on the back of the hand)
    state = {**state, **{f"{c}.injury": v or "" for c, v in (panel.get("injury") or {}).items()}}
    shot = str(panel.get('shot') or 'medium shot')
    # The framing goes first: the model weighs early text most, and with a location sheet
    # attached it otherwise redraws the sheet's establishing view for every panel.
    pieces = [f"Composition: {shot}, framed exactly like this: {panel['action'].strip()}",
              *staging_lines(bible, panel), bible["style"].strip()]
    if TIGHT_SHOT.search(shot):
        # Character strings end in footwear; without this the model widens to full body.
        pieces.insert(1 + len(staging_lines(bible, panel)), "The camera is very close: the subject named above fills the frame edge to edge; "
                         "legs, feet and the wider surroundings are out of frame, and any body part shown "
                         "clearly belongs to a person whose body continues out of frame")
    if refs:
        pieces.append("Draw every character and object exactly as in their attached reference sheet: "
                      "characters keep the same face, skin tone, hair, build and outfit; objects keep "
                      "the same type, shape, colour and materials; places keep the same layout, "
                      "structures, window and door counts. The sheets only show what things look like: never "
                      "copy a sheet's camera angle, framing or composition; frame this picture only as the "
                      "composition above says" +
                      ("; match the art style and rendering of the attached style reference image" if style_ref else ""))
    elif style_ref:
        pieces.append("Match the art style and rendering of the attached style reference image exactly: its ink linework, "
                      "hard cel shadows and palette; copy none of its subject or composition")
    # With a computed camera, the map says what is in frame; the full layout text would
    # list things behind the camera too (and the model would draw them).
    view = panel.get("camera") and loc.get("map")
    pieces.append(f"{shot[:1].upper() + shot[1:]}. {SETTING_TAGS[loc['setting']]}: "
                  f"{location_text(panel['location'], loc, state, with_layout=not view and not is_close(panel))}")
    if view:
        names = {c: str(bible["characters"][c]["identity"]).split(":")[0].strip()
                 for c in bible["characters"]}
        pieces += cam.camera_text(cam.analyse(map_now(panel["location"], loc, state), panel["camera"], panel.get("positions")), names)
    if chars:
        # creatures (bible `creature: true`: a dragon, a horse with a name) are counted apart from people
        beasts = [c for c in chars if bible["characters"][c].get("creature")]
        # a group entry (bible `count: 4`, e.g. "the other four strays") counts as that many people
        n = sum(int(bible["characters"][c].get("count", 1)) for c in chars if c not in beasts)
        nb = len(beasts)
        counts = ([("one person" if n == 1 else f"exactly {n} people")] if n else []) + \
                 ([("one creature" if nb == 1 else f"exactly {nb} creatures")] if nb else [])
        people = " and ".join(counts)
        facing = panel.get("facing") or {}
        poses = panel.get("pose") or {}
        lines = [character_string(c, bible["characters"][c], state, bible, facing.get(c, "front"))
                 + (f"; POSE: {poses[c]}" if poses.get(c) else "") for c in chars]
        # only the pose's own subject: "the dead hound's head in her lap" doesn't make her a body
        still = [c for c in chars if re.search(r"motionless|\blimp\b|(?<!the )(?<!a )\bdead\b|unconscious|lifeless|corpse",
                                                re.split(r"[,;]", str(poses.get(c, "")))[0], re.I)]
        if still:   # "exactly 2 people" alone gets a body drawn as a second active person
            people += (f", of whom {len(still)} {'is a body' if len(still) == 1 else 'are bodies'} "
                       f"lying motionless and taking no part in the action")
        extras = f" plus {panel['extras']}" if panel.get("extras") else ""
        pieces.append(f"Featuring {people}{extras}: " + " | ".join(lines))
        if any("palm" in str(state.get(f"{c}.injury") or "") for c in chars):
            pieces.append("A cut on the palm is on the inner side of the hand only: it shows only where the palm is turned "
                          "to the viewer, and the back of the hand, the knuckles and the wrist are smooth and unmarked")
        # Two people in frame: the model lends one person's hat to the other unless told not to.
        # "no cap" is not a cap (Wren's cropped hair says "no cap"); creatures have no hats to lend
        hat = lambda l: any(find_unnegated(l, w) for w in ("cap", "hat", "beanie", "helmet", "hood", "bandana"))  # noqa: E731
        names = {c: str(bible["characters"][c]["identity"]).split(":")[0].strip() for c in chars}
        hatted = [c for c, l in zip(chars, lines) if hat(l)]
        bare = [c for c in chars if c not in hatted and not bible["characters"][c].get("creature")]
        if hatted and bare:
            pieces.append(f"Only {' and '.join(names[c] for c in hatted)} wears headwear; "
                          f"{' and '.join(names[c] for c in bare)} is bareheaded, with no hat or cap")
    elif panel.get("extras"):
        pieces.append(f"Featuring {panel['extras']}")
    else:
        pieces.append("No people in frame")
    if panel.get("props"):
        pieces.append("Objects in the scene: " + "; ".join(prop_desc(bible, i) for i in panel["props"]))
    if panel.get("scene"):
        pieces.append("What is going on at this moment, which the picture must fit (it decides the pose, the "
                      "tension, where the eyes look and where the light comes from; someone named only here is "
                      "out of frame, or shows only as the part the composition names): "
                      + str(panel["scene"]).strip())
    pieces.append(f"Action: {panel['action'].strip()}")
    pieces += fx_lines(bible, panel)
    if panel.get("bystanders"):
        who = [str(bible["characters"][c]["identity"]).split(":")[0].strip() for c in panel["bystanders"]]
        pieces.append(f"In the background and taking no part, but clearly to be seen where the placement puts them: "
                      f"{'; '.join(who)}. They are small, never in front of the main figures")
    if panel.get("blocking"):
        pieces.append(f"Positions: {panel['blocking'].strip()}")
    for k in bible.get("prompt_state_keys") or []:
        if state.get(k) is not None:
            pieces.append(f"{k.capitalize()}: {state[k]}")
    pieces.append(f"Lighting: {panel['lighting'].strip()}")
    for _, _, rule in constraint_for(bible, state):
        if rule.get("append"):
            pieces.append(rule["append"].strip())
    # The style's fire-glow wording leaks flames into rooms that have none.
    if not re.search(r"fire|flame|burn|blaz|ember|smoulder", ". ".join(x for x in pieces if x != bible["style"].strip()), re.I):
        pieces.append("No fire, flames or embers anywhere in the picture")
    pieces.append(bible.get("negative", "no text, no speech bubbles, no captions, no lettering, no watermark").strip())
    return ". ".join(p.rstrip(".") for p in pieces) + "."


def check(comic, part_no):
    bible = load(comic / "bible.yaml")
    ledger = load(comic / "state.yaml")
    script = load(comic / "parts" / f"part-{part_no:02d}.yaml")
    errors, warns, prompts = [], [], []
    narr_words, narr_panels = 0, set()

    for field in ("style", "characters", "locations"):
        if not bible.get(field):
            errors.append(f"bible.yaml: missing '{field}'")
    if errors:
        return errors, warns, prompts

    families = bible.get("families") or {}
    for cid, char in bible["characters"].items():
        fam = char.get("family")
        if fam and fam not in families:
            errors.append(f"character '{cid}': family '{fam}' not defined under families:")
        if fam and not char.get("heritage") and not (families.get(fam) or {}).get("heritage"):
            errors.append(f"family '{fam}': needs a 'heritage' (ethnicity + skin tone) string")
        if fam and char.get("heritage") and not char.get("heritage_reason"):
            errors.append(f"character '{cid}': overrides family '{fam}' heritage without "
                          f"'heritage_reason' (adopted? mixed parentage?) — relatives must match")
        if not fam and not char.get("heritage") and not char.get("creature"):
            warns.append(f"character '{cid}': no heritage/family — ethnicity and skin tone "
                         f"will drift unless they're in the identity string")
        outfit = char.get("outfit")
        if isinstance(outfit, str) and len(outfit.split()) < 10:
            warns.append(f"character '{cid}': outfit is thin ({len(outfit.split())} words) — "
                         f"give colours, fit, materials, and pin prints/logos to front or back")
        if isinstance(outfit, dict) and not outfit.get("base"):
            errors.append(f"character '{cid}': outfit dict needs 'base'")
        ident = str(char.get("identity", "")).lower()
        if (fam or char.get("heritage")) and any(w in ident for w in SKIN_WORDS):
            errors.append(f"character '{cid}': skin tone/ethnicity belongs in heritage, not "
                          f"identity — two sources can contradict each other")

    props = bible.get("props") or {}
    for pid_, prop in props.items():
        if not (prop or {}).get("description"):
            errors.append(f"prop '{pid_}': needs a description (type, colour, shape, materials, wear)")
    for where, setmap in [("initial", ledger.get("initial") or {})] + \
            [(ev.get("at"), ev.get("set") or {}) for ev in ledger.get("events") or []]:
        for k, v in setmap.items():
            if k.rsplit(".", 1)[-1] in PROP_KEYS:
                for i in prop_ids(v):
                    if i not in props:
                        errors.append(f"state.yaml ({where}): {k} = '{i}' isn't a prop id. Define it under "
                                      f"props: in bible.yaml so it looks the same in every panel")

    ledger_keys = set((ledger.get("initial") or {}))
    for ev in ledger.get("events") or []:
        ledger_keys |= set(ev.get("set") or {})
    for k in sorted(ledger_keys):
        cid, dot, attr = k.partition(".")
        if not dot:
            continue
        if cid in bible["locations"]:
            continue
        if cid not in bible["characters"]:
            errors.append(f"state.yaml: '{k}' refers to unknown character or location '{cid}'")
        elif attr == "hair" and not bible["characters"][cid].get("hair"):
            errors.append(f"state.yaml: '{k}' changes hair, but '{cid}' has no 'hair' field in "
                          f"bible.yaml — move hair out of identity so the two can't contradict")

    if len(str(bible.get("style", "")).split()) < 20:
        warns.append("bible.style is short — pin down line art, colouring, shading, palette and "
                     "proportions, or the look will drift between generations")

    seen = set()
    scenes = scenes_in_force(script.get("panels"))
    present = present_in_force(script.get("panels"))
    for panel in script.get("panels") or []:
        panel = {**panel, "scene": scenes.get(panel.get("id"), "")}
        try:    # a panel added later has a high number; state_at: p76 gives it the world as of p76
            state_key = panel_key(part_no, panel.get("state_at") or panel.get("id"))
            panel = add_bystanders(panel, present.get(panel.get("id")), bible["locations"].get(panel.get("location")) or {},
                                   state_at(ledger, state_key))
        except cam.MapError as e:
            errors.append(f"{panel.get('id')}: present: {e}")
        except ValueError:
            pass    # a malformed id is reported below
        pid = panel.get("id", "?")
        tag = f"{pid}"
        try:
            key = panel_key(part_no, pid)
        except ValueError as e:
            errors.append(str(e))
            continue
        if pid in seen:
            errors.append(f"{tag}: duplicate panel id")
        seen.add(pid)

        # letter.py's FRAMES / GAPS: anything else crashes the render with a KeyError
        if panel.get("frame") and panel["frame"] not in ("full", "bleed", "wide", "tall", "inset", "half"):
            errors.append(f"{tag}: frame '{panel['frame']}' must be one of full, bleed, wide, tall, inset, half")
        if panel.get("gap") and panel["gap"] not in ("tight", "normal", "pause", "scene"):
            errors.append(f"{tag}: gap '{panel['gap']}' must be one of tight, normal, pause, scene")

        for req in ("location", "action", "lighting"):
            if not panel.get(req):
                errors.append(f"{tag}: missing '{req}'")
        if any(not panel.get(r) for r in ("location", "action", "lighting")):
            continue

        loc = bible["locations"].get(panel["location"])
        if not loc:
            errors.append(f"{tag}: unknown location '{panel['location']}' (add it to bible.yaml)")
            continue
        if loc.get("setting") not in SETTING_TAGS:
            errors.append(f"location '{panel['location']}': setting must be interior or exterior")
            continue
        if panel.get("setting") and panel["setting"] != loc["setting"]:
            errors.append(f"{tag}: setting '{panel['setting']}' but location "
                          f"'{panel['location']}' is {loc['setting']}")

        for c in panel.get("characters") or []:
            if c not in bible["characters"]:
                errors.append(f"{tag}: unknown character '{c}' (add a lock string to bible.yaml)")
            elif not bible["characters"][c].get("identity"):
                errors.append(f"character '{c}': missing 'identity' lock string")
        speakers = {t.get("speaker") for t in panel.get("text") or []
                    if t.get("type") in ("speech", "shout", "whisper", "song")}
        for s in speakers - set(panel.get("characters") or []) - {None, "offpanel"}:
            warns.append(f"{tag}: '{s}' speaks but isn't in characters (use speaker: offpanel "
                         f"if they're out of frame)")

        if panel.get("camera") and not loc.get("map"):
            errors.append(f"{tag}: camera given but location '{panel['location']}' has no map")
        elif panel.get("camera"):
            try:
                st_now = state_at(ledger, state_key)
                view = cam.analyse(map_now(panel["location"], loc, st_now), panel["camera"], panel.get("positions"))
                text = " ".join(str(panel.get(f, "")) for f in ("action", "blocking", "extras"))
                for name, desc, why in view["hidden"]:
                    words = {name.replace("_", " ")} | set(loc["map"]["landmarks"][name].get("aliases") or [])
                    for w in words:
                        if find_unnegated(text, w):
                            errors.append(f"{tag}: action/blocking mentions the {w}, but from this camera "
                                          f"it is {why}")
                for who, side, depth, off in view["placed"]:
                    if who not in (panel.get("characters") or []):
                        warns.append(f"{tag}: position given for '{who}', who isn't in characters")
                    if off:
                        warns.append(f"{tag}: '{who}' is {off} of this camera")
            except cam.MapError as e:
                errors.append(f"{tag}: camera: {e}")
        elif loc.get("map") and len(panel.get("characters") or []) + bool(panel.get("extras")) > 0 \
                and "close-up" not in str(panel.get("shot", "")):
            warns.append(f"{tag}: '{panel['location']}' has a map; set camera: so left/right and what's "
                         f"in frame stay consistent")
        # Everyone the action or blocking names must be in characters, or the generator invents a stranger.
        named_text = " ".join(str(panel.get(f, "")) for f in ("action", "blocking", "pose", "shot"))
        for cid, ch in (bible.get("characters") or {}).items():
            if cid in (panel.get("characters") or []):
                continue
            ident = str((ch or {}).get("identity") or "")
            label = ident.split(":")[0] if ":" in ident[:40] else ""
            first = label.split()[0] if label.split() else ""
            # only real names ("Cassian Vale: ..."), not descriptions ("the woman from the granary: ...")
            if not first[:1].isupper() or first in ("The", "A", "An", "His", "Her", "Their"):
                continue
            if re.search(rf"\b{re.escape(first)}\b", named_text):
                warns.append(f"{tag}: '{first}' is named in action/blocking but '{cid}' isn't in characters")
        for i in panel.get("props") or []:
            if i not in props:
                errors.append(f"{tag}: prop '{i}' isn't defined under props: in bible.yaml")
        state = state_at(ledger, state_key)
        for c, f in (panel.get("facing") or {}).items():
            if c not in (panel.get("characters") or []):
                errors.append(f"{tag}: facing given for '{c}', who isn't in characters")
            if f not in ("front", "side", "back"):
                errors.append(f"{tag}: facing '{f}' must be front, side or back")
            outfit = state.get(f"{c}.outfit", (bible["characters"].get(c) or {}).get("outfit"))
            if f == "back" and not (isinstance(outfit, dict) and outfit.get("back")):
                warns.append(f"{tag}: '{c}' is seen from behind but their outfit has no 'back' "
                             f"description — front prints tend to get copied onto the back")
        for k in ("time", "weather"):
            if panel.get(k) and state.get(k) and norm(panel[k]) != norm(state[k]):
                errors.append(f"{tag}: {k} '{panel[k]}' contradicts ledger ({k} = '{state[k]}'); "
                              f"add a ledger event if it really changed")

        authored = " ".join(str(panel.get(f, "")) for f in ("action", "lighting", "extras", "blocking"))
        scan = authored + " " + loc.get("description", "")
        for skey, sval, rule in constraint_for(bible, state):
            for term in rule.get("forbid") or []:
                if find_unnegated(scan, term):
                    errors.append(f"{tag}: '{term}' but ledger has {skey} = {sval}")
        for phrase in SETTING_CONFLICTS[loc["setting"]]:
            if find_unnegated(authored, phrase):
                (errors if phrase in HARD_SETTING_WORDS else warns).append(f"{tag}: '{phrase}' in an {loc['setting']} location — "
                             f"is this the right location?")
        if panel.get("beat") and panel["beat"] not in BEATS:
            errors.append(f"{tag}: beat must be one of {', '.join(BEATS)}")
        if panel.get("beat") == "impact" and not panel.get("react"):
            warns.append(f"{tag}: an impact beat with no react: list — name two things the world does "
                         f"(stone cracking, dust thrown in a ring, cloth snapping); the reaction sells the force")
        for fx in panel.get("fx") or []:
            if not isinstance(fx, dict) or fx.get("power") not in (bible.get("powers") or {}):
                errors.append(f"{tag}: fx needs power: one of the bible's powers: "
                              f"({', '.join(bible.get('powers') or {}) or 'none defined'})")
            elif fx.get("flow", "strike") not in FLOWS:
                errors.append(f"{tag}: fx flow must be one of {', '.join(FLOWS)}")
        staged = " ".join(str(panel.get(k) or "") for k in ("shot", "action", "pose"))
        if VAGUE_ACTION.search(staged):
            warns.append(f"{tag}: '{VAGUE_ACTION.search(staged).group(0)}' — generators ignore vague action words; "
                         f"name the camera, the instant and what reacts (references/action-staging.md)")
        if DEGREE_TILT.search(str(panel.get("shot") or "")):
            warns.append(f"{tag}: the shot asks for a tilt in degrees, which the generator ignores — "
                         f"set the panel's tilt: instead (the letterer slants the frame)")
        for w in STYLE_WORDS:
            if re.search(r"\b" + re.escape(w) + r"\b", authored, re.I):
                errors.append(f"{tag}: '{w}' in action/lighting changes the art style — "
                              f"style lives only in bible.style")
        if '"' in authored or "“" in authored:
            errors.append(f"{tag}: quotation marks in action/lighting — dialogue belongs in text[], "
                          f"never in the image prompt")
        for phrase in TEXT_LEAK:
            if phrase in authored.lower():
                warns.append(f"{tag}: '{phrase}' invites rendered text; describe it without words")
        for t in panel.get("text") or []:
            words = str(t.get("text", ""))
            if len(words.split()) > 25:
                warns.append(f"{tag}: {t.get('type')} by {t.get('speaker')} is "
                             f"{len(words.split())} words — split it (max ~25)")
            if t.get("type") not in ("speech", "shout", "whisper", "song", "thought", "narration", "sfx"):
                errors.append(f"{tag}: text type '{t.get('type')}' unknown")

            if t.get("type") == "narration":
                narr_words += len(words.split())
                narr_panels.add(pid)

        if not any(e.startswith(tag + ":") for e in errors):
            prompts.append((pid, panel, state))

    people = [p for p in script.get("panels") or [] if p.get("characters")]
    bare = [str(p.get("id", "?")) for p in people if not scenes.get(p.get("id"))]
    if bare:
        warns.append(f"part: {len(bare)} of {len(people)} panels with people have no scene: in force "
                     f"({', '.join(bare[:12])}{', ...' if len(bare) > 12 else ''}); each panel is drawn alone, so "
                     f"say what is going on (SKILL.md, 'Say what is going on')")
    similes = [str(p.get("id", "?")) for p in script.get("panels") or [] if SIMILE.search(str(p.get("action") or ""))]
    if similes:
        warns.append(f"part: the action of {', '.join(similes)} has a simile; the generator draws it literally or "
                     f"not at all. Say what is seen instead")

    splashes = [p.get("id", "?") for p in script.get("panels") or [] if p.get("splash")]
    if len(splashes) > 2:
        warns.append(f"part: {len(splashes)} splash panels ({', '.join(splashes)}); the rule is one or two a "
                     f"chapter, at its real peak (pacing-review.md, rule 9)")
    for p in script.get("panels") or []:
        if p.get("splash") and len(p.get("text") or []) > 1:
            warns.append(f"{p.get('id', '?')}: a splash panel carries no lettering or one short line "
                         f"(pacing-review.md, rule 9)")
    n_panels = len(script.get("panels") or [])
    if n_panels and narr_words / n_panels > NARRATION_BUDGET:
        warns.append(f"part: {narr_words} narration words over {n_panels} panels "
                     f"({narr_words / n_panels:.0f} a panel, {len(narr_panels)} panels captioned); "
                     f"budget is under {NARRATION_BUDGET} a panel — keep only what the picture can't show "
                     f"(references/webtoon-lettering.md, 'Narration carries only what the picture can't')")

    return errors, warns, prompts


SHEET_LAYOUT = (
    "Character reference sheet (model sheet) of ONE character on a plain light-grey background "
    "with soft studio lighting, every figure fully rendered and painted with realistic shading, not "
    "flat line art. Exactly three full-body views of the same person at the same scale, standing "
    "side by side with wide empty space between them so they never overlap: front view on the left, "
    "side profile in the middle, back view on the right. Neutral expression, relaxed standing pose, "
    "arms slightly away from the body so the whole outfit is visible")


PROP_LAYOUT = (
    "Object reference sheet of ONE prop on a plain light-grey background with soft studio "
    "lighting, fully rendered and painted with realistic shading, not flat line art: the same object shown from the front, the side, the back and from above, plus a "
    "close-up of its most distinctive detail, all at a consistent scale. No people, no hands")


def prop_sheet_prompt(bible, look, prev, style_ref):
    pieces = [bible["style"].strip(), look.get("sheet_layout") or PROP_LAYOUT]
    if prev:
        pieces.append("This is the same object as the attached reference sheet; only these details "
                      "change, as described below")
    if style_ref:
        pieces.append(f"The attached {Path(style_ref).name} is a STYLE reference only: match its "
                      f"painting technique, rendering, lighting and palette, but draw only the object described here")
    pieces.append(f"Object: {look['object']}")
    pieces.append(bible.get("negative", "no text").strip() + ", no labels, no arrows, no colour swatches")
    return ". ".join(p.rstrip(".") for p in pieces) + "."


LOCATION_LAYOUT = (
    "Environment reference sheet of ONE location with no people or animals in it, on a single "
    "page: three views of the same place, separated by clear gutters: a wide establishing view, "
    "a second wide view from another spot further to one side, and a closer view of its most "
    "important feature. No floor plan, no diagrams. Every structure, window, door and piece of "
    "furniture is identical and in the same position in every view, and keeps the same side: never "
    "mirror or flip a view, never swap left and right")


def location_sheet_prompt(bible, look, prev, style_ref):
    pieces = [bible["style"].strip(), look.get("sheet_layout") or LOCATION_LAYOUT]
    if prev:
        changed = [k for k in look if look.get(k) != prev["look"].get(k)]
        pieces.append("This is the same place as the attached reference sheet, with the same layout "
                      "and structures; only these things change: " + (", ".join(changed) or "nothing"))
    if style_ref:
        pieces.append(f"The attached {Path(style_ref).name} is a STYLE reference only: match its "
                      f"painting technique, rendering, lighting and palette, but draw only the place described here")
    pieces.append(f"Place: {look['place']}")
    if look.get("layout"):
        pieces.append(f"Exact layout and counts: {look['layout']}")
    for k, v in look.items():
        if k not in ("place", "layout", "sheet_layout"):
            pieces.append(f"{k.capitalize()}: {v}")
    pieces.append("neutral overcast daylight so every detail is visible")
    pieces.append(bible.get("negative", "no text").strip() + ", no labels on the floor plan, no arrows")
    return ". ".join(p.rstrip(".") for p in pieces) + "."


HEALED = ("The person is fully healed: clean smooth skin on the hands, wrists, face and legs, with no cut, stitches, "
          "scar, blood or mark anywhere, even where the attached sheet shows one")


def sheet_prompt(bible, look, prev, style_ref):
    if "place" in look:
        return location_sheet_prompt(bible, look, prev, style_ref)
    if "object" in look:
        return prop_sheet_prompt(bible, look, prev, style_ref)
    pieces = [bible["style"].strip(), look.get("sheet_layout") or SHEET_LAYOUT]
    if prev:
        changed = [k for k in look if look.get(k) != prev["look"].get(k)]
        removed = [k for k in prev["look"] if k not in look]
        what = ", ".join(changed + [f"no longer: {k}" for k in removed]) or "nothing"
        pieces.append(f"This is the same person as the attached reference sheet: identical face, "
                      f"skin tone, build and proportions. Only these things change: {what}")
    if style_ref:
        pieces.append(f"The attached {Path(style_ref).name} is a STYLE reference only: match its "
                      f"painting technique, rendering, lighting and palette exactly, but copy none of its "
                      f"content. Draw only the character described here")
    pieces.append(f"Character: {identity_line(look)}")
    if look.get("hair"):
        pieces.append(f"Hair: {look['hair']}")
    outfit = look.get("outfit")
    if isinstance(outfit, dict):
        pieces.append(f"Outfit: {outfit['base']}")
        if outfit.get("front"):
            pieces.append(f"Front of outfit, visible only in the front and side views "
                          f": {outfit['front']}")
        pieces.append(f"Back of outfit, in the back view: "
                      f"{outfit.get('back', 'plain, with no prints or logos')}")
        if outfit.get("details"):
            pieces.append(f"Accessories: {outfit['details']}")
    elif outfit:
        pieces.append(f"Outfit: {outfit}")
    for k, v in look.items():
        if k not in ("heritage", "identity", "sheet_layout") + LOOK_KEYS:
            pieces.append(f"{k.capitalize()}, shown in every view where it would be visible: {v}")
    # a palm faces the thigh in all three standing views; drawn anyway, the cut landed on the back of the
    # hand on fourteen of Wren's sheets and from there on every panel they were attached to (rebirth 40-44)
    if "palm" in str(look.get("injury") or ""):
        pieces.append("The palms face inward against the thighs in every view, so the cut on the palm can NOT be seen "
                      "anywhere on this sheet: the backs of both hands, the knuckles and the wrists are clean, smooth "
                      "skin with no cut, stitches, scar or mark, even where the attached sheet shows one")
    elif prev and prev["look"].get("injury") and not look.get("injury"):
        pieces.append(HEALED)
    pieces.append(bible.get("negative", "no text").strip() + ", no labels, no arrows, no colour swatches")
    return ". ".join(p.rstrip(".") for p in pieces) + "."


def _sheet_entry(comic, manifest, key, stem, look, at, pending):
    h = look_hash(look)
    versions = manifest.setdefault(key, [])
    entry = next((v for v in versions if v["look_hash"] == h), None)
    if not entry:
        n = max([int(v["version"]) for v in versions] + [0]) + 1   # never reuse a number: old versions may have been dropped
        while (comic / f"refsheets/{stem}-v{n}.png").exists():
            n += 1
        entry = {"version": n, "look_hash": h, "first_needed": at,
                 "image": f"refsheets/{stem}-v{n}.png", "approved": False, "look": look}
        versions.append(entry)
    entry["_stem"] = stem
    ready = entry.get("approved") and (comic / entry["image"]).exists()
    if not ready and all(e is not entry for _, e in pending):
        pending.append((key, entry))
    return entry


def _prune_stale(comic, manifest, part_no, used):
    """Drop looks this part created but no longer uses (the bible or ledger was edited
    before their sheet was ever drawn), then renumber the undrawn versions so a real
    sheet never waits behind a phantom predecessor."""
    for key, versions in manifest.items():
        keep = [v for v in versions if id(v) in used or v.get("approved")
                or (comic / v["image"]).exists() or not str(v["first_needed"]).startswith(f"{part_no}/")]
        drawn = [int(v["version"]) for v in keep if v.get("approved") or (comic / v["image"]).exists()]
        floor = max(drawn + [0])
        for i, v in enumerate([v for v in keep if not (v.get("approved") or (comic / v["image"]).exists())], floor + 1):
            if v["version"] != i:
                stem = v.get("_stem") or Path(v["image"]).stem.rsplit("-v", 1)[0]
                v["version"], v["image"] = i, f"refsheets/{stem}-v{i}.png"
        versions[:] = keep
    for versions in manifest.values():
        for v in versions:
            v.pop("_stem", None)


def resolve_sheets(comic, bible, ledger, part_no, entries):
    """Map every character look used in this part onto a versioned sheet in refsheets.yaml,
    adding entries for new looks. Returns (manifest, {pid: [sheet entries]}, [new/unready])."""
    manifest = load(comic / "refsheets.yaml") if (comic / "refsheets.yaml").exists() else {}
    per_panel, pending = {}, []
    for pid, panel, state in entries:
        at = f"{part_no}/{pid}"
        sheets = []
        for cid in panel.get("characters") or []:
            if bible["characters"][cid].get("sheet") is False:
                continue   # minor character: text lock only
            # identical twins: `sheet_as: other_id` draws from (and attaches) the other's sheet
            src = bible["characters"][cid].get("sheet_as") or cid
            look = look_of(src, bible["characters"][src], state, bible)
            e = _sheet_entry(comic, manifest, src, src, look, at, pending)
            if not any(x is e for x in sheets):
                sheets.append(e)
        used = list(panel.get("props") or [])
        for cid in panel.get("characters") or []:
            for k in PROP_KEYS:
                used += prop_ids(state.get(f"{cid}.{k}"))
        lid = panel["location"]
        items = [(f"prop:{i}", f"prop-{i}", prop_look(bible, i))
                 for i in dict.fromkeys(used) if (bible.get("props") or {}).get(i, {}).get("sheet")]
        if bible["locations"][lid].get("sheet"):
            items.insert(0, (f"loc:{lid}", f"loc-{lid}", location_look(lid, bible["locations"][lid], state)))
        for key, stem, look in items:
            sheets.append(_sheet_entry(comic, manifest, key, stem, look, at, pending))
        per_panel[pid] = sheets
    _prune_stale(comic, manifest, part_no, {id(e) for sh in per_panel.values() for e in sh})
    return manifest, per_panel, pending


def style_ref_path(comic, bible):
    ref = bible.get("style_reference")
    return ref if ref and (comic / ref).exists() else None


def panel_style_ref(comic, bible, part_no, pid, panel):
    """The style image a panel request attaches. Never a character sheet (it would draw that
    character into the scene): a finished panel, from the panel's own `style_ref: panels/..`,
    else the bible's `panel_style_reference`, else `style_reference` if that is not a sheet."""
    own = f"panels/{part_no:02d}-{pid}.png"   # don't reference a panel to redraw itself
    choice = panel.get("style_ref")
    if choice is False:   # content unlike the swatch (space, abstract): it leaks in
        return None
    if isinstance(choice, str):
        return choice if choice != own and (comic / choice).exists() else None
    for key in ("panel_style_reference", "style_reference"):
        ref = bible.get(key)
        if ref and (comic / ref).exists() and ref != own and not re.search(r"-v\d+\.png$", ref):
            return ref
    return None


def closest_prev(comic, versions, entry):
    """The earlier sheet a new look is drawn from: the one whose look differs least, not
    simply the last one (Wren's age-12 dress must not be drawn from her disguise sheet).
    A change of age or identity costs most, so a new age is established once and its other
    outfits chain from it. Ties go to the latest. `from: N` on the entry pins it by hand.
    Sheets that were approved but moved away (rejected) are skipped."""
    earlier = [v for v in versions if v["version"] < entry["version"]
               and not (v.get("approved") and not (comic / v["image"]).exists())]
    if entry.get("from"):
        return next((v for v in earlier if v["version"] == entry["from"]), None)
    look = entry["look"]

    def cost(v):
        old = v["look"]
        keys = set(look) | set(old)
        diff = [k for k in keys if look.get(k) != old.get(k)]
        # ties: an approved sheet (latest first), else the earliest waiting one, so sibling
        # looks of a new age all wait on that one sheet instead of queuing behind each other
        ok = bool(v.get("approved"))
        return (sum(10 if k in ("age", "identity") else 1 for k in diff), not ok,
                -v["version"] if ok else v["version"])
    return min(earlier, key=cost, default=None)


def write_sheets(comic, bible, part_no, manifest, pending):
    style_ref = style_ref_path(comic, bible)
    out = comic / "parts" / f"part-{part_no:02d}.sheets.md"
    jobs_out = comic / "parts" / f"part-{part_no:02d}.sheet-jobs.json"
    lines = [f"# Part {part_no}: reference sheets (characters, props, locations) needed first", "",
             "Generate these before any panel. For each one, attach the listed images, paste the "
             "prompt, and save the result at the path shown. Claude checks each sheet before "
             "it is approved.", ""]
    jobs = []
    anchor = bible.get("style_reference")
    anchor_pending = anchor and not style_ref and any(e["image"] == anchor for _, e in pending)
    for cid, entry in pending:
        if anchor_pending and entry["image"] != anchor:
            lines += [f"## {cid} v{entry['version']}  →  {entry['image']}",
                      f"Wait: generate this after the style anchor {anchor} is approved, so every "
                      f"sheet is drawn in the same style. Run --write again to get its prompt.", ""]
            continue
        prev = closest_prev(comic, manifest[cid], entry)
        if "CONFIRM" in yaml.safe_dump(entry["look"]):
            lines += [f"## {cid} v{entry['version']}  →  {entry['image']}",
                      f"Wait: bible.yaml still marks parts of {cid}'s look as CONFIRM. Settle those "
                      f"details and remove the markers first. A sheet drawn from a guess locks the guess in.", ""]
            continue
        if prev and not prev.get("approved"):
            # a changed look is drawn *from* the previous sheet, so it has to exist first
            lines += [f"## {cid} v{entry['version']}  →  {entry['image']}",
                      f"Wait: generate this after {cid} v{prev['version']} is approved, because it is "
                      f"drawn from that sheet. Run --write again to get its prompt.", ""]
            continue
        seed_for = bible.get("anchor_seed_sheet") or (anchor if not style_ref else None)
        seed = bible.get("anchor_seed") if entry["image"] == seed_for else None
        seed = seed if seed and (comic / seed).exists() else None
        attach = list(dict.fromkeys(([prev["image"]] if prev else []) + ([style_ref] if style_ref else [])
                                    + ([seed] if seed else [])))
        prompt = (sheet_prompt(bible, entry["look"], prev, None if prev and style_ref == prev["image"] else style_ref)
                  + (f" The attached {Path(seed).name} is an earlier illustration of this same character: "
                     f"keep their face, hair and that exact art style, but redraw them as a clean reference "
                     f"sheet following the description above." if seed else ""))
        kind = "location" if cid.startswith("loc:") else "prop" if cid.startswith("prop:") else "character"
        lid = cid[4:] if cid.startswith("loc:") else None
        # sheet_refs: [<sheet id>, ...] on a prop or location attaches other approved sheets (the creature
        # lying in a wreck, the prop a place is built around) so the sheet draws them as they are. A sheet
        # id that has no approved version yet makes this sheet wait for it.
        src = (bible["locations"].get(lid) if lid else
               (bible.get("props") or {}).get(cid[5:]) if cid.startswith("prop:") else None) or {}
        waiting = []
        for rid in src.get("sheet_refs") or []:
            ok = [v for v in manifest.get(rid, []) if v.get("approved") and (comic / v["image"]).exists()]
            if not ok:
                waiting.append(rid)
                continue
            img = ok[-1]["image"]
            attach = attach + [img]
            prompt += (f" The attached {Path(img).name} is the approved reference sheet of {rid.split(':')[-1]}: "
                       f"draw it exactly as on that sheet (shape, size, scales, head, colours); only its pose and "
                       f"placement are as described above.")
        if waiting:
            lines += [f"## {cid} v{entry['version']}  ->  {entry['image']}",
                      f"Wait: generate this after {', '.join(waiting)} is approved, because it is drawn with "
                      f"that sheet attached. Run --write again to get its prompt.", ""]
            continue
        if lid and bible["locations"][lid].get("map"):
            plan = f"maps/{lid}.png"
            (comic / "maps").mkdir(exist_ok=True)
            cam.draw_map(bible["locations"][lid]["map"], comic / plan, title=lid)
            attach = attach + [plan]
            prompt += (f" The attached {lid}.png is a top-down plan diagram of this place: use it only to place "
                       f"the structures relative to each other. Do not draw the diagram itself.")
        lines += [f"## {cid} v{entry['version']}  →  {entry['image']}",
                  f"Attach: {', '.join(attach) if attach else 'nothing'}", "",
                  "```", prompt, "```", ""]
        jobs.append({"id": f"{cid}:{entry['version']}", "kind": f"{kind}_sheet", "out": entry["image"],
                     "attach": attach, "prompt": prompt})
    out.write_text("\n".join(lines), encoding="utf-8")
    jobs_out.write_text(json.dumps(jobs, indent=1, ensure_ascii=False), encoding="utf-8")
    return out


def write_prompts(comic, bible, part_no, entries, per_panel):
    style_ref = style_ref_path(comic, bible)
    out = comic / "parts" / f"part-{part_no:02d}.prompts.md"
    lines = [f"# Part {part_no}: image prompts", "",
             "For each panel, attach the listed images, then paste the prompt exactly as written. "
             f"Save each result as `panels/{part_no:02d}-<id>.png`. Don't add dialogue; "
             "lettering is done afterwards.", ""]
    jobs = []
    for pid, panel, state in entries:
        sheets = per_panel.get(pid, [])
        # A sheet as style reference would put that character (or their old look) into the
        # scene, so panels take only a panel or a people-free swatch as style reference.
        ref = panel_style_ref(comic, bible, part_no, pid, panel)
        if is_close(panel):   # a place sheet turns a close-up back into the establishing shot
            sheets = [e for e in sheets if not e["image"].startswith("refsheets/loc-")]
        # skip_refs: [prop:buyers_carriage, loc, details, <character id>] leaves those images off a heavy
        # request (rebirth 11/p81 and p95 timed out three times each with six sheets and a detail crop
        # attached); the text description still goes in the prompt
        skip = set(panel.get("skip_refs") or [])
        def skipped(img):
            name = Path(img).stem
            return any(name == f"{k.replace(':', '-')}" or name.startswith(f"{k.replace(':', '-')}-v")
                       or (k == "loc" and name.startswith("loc-")) for k in skip)
        sheets = [e for e in sheets if not skipped(e["image"])]
        attach = list(dict.fromkeys([e["image"] for e in sheets] + ([ref] if ref else [])))
        prompt = build_prompt(bible, panel, state, refs=sheets, style_ref=ref)
        # detail crops (a hand, a scar) cut from approved art, for features the sheet doesn't show well
        for cid in [] if "details" in skip else panel.get("characters") or []:
            for d in bible["characters"][cid].get("details") or []:
                if (comic / d["image"]).exists():
                    attach.append(d["image"])
                    who = str(bible["characters"][cid]["identity"]).split(":")[0].strip()
                    prompt = prompt.rstrip(".") + (f". The attached {Path(d['image']).name} is a close-up of {who}'s "
                                                   f"{d['note']}: whenever it is visible in this picture, draw it exactly "
                                                   f"like that close-up; never draw it any other way. Do not copy the "
                                                   f"close-up's framing.")
        if "CONFIRM" in prompt:
            sys.exit(f"{pid}: prompt still contains a CONFIRM marker; settle it in bible.yaml first")
        jobs.append({"id": pid, "kind": "panel", "out": f"panels/{part_no:02d}-{pid}.png",
                     "attach": attach, "prompt": prompt, "aspect": panel.get("aspect") or FRAME_ASPECT.get(panel.get("frame", "full"), "portrait")})
        lines += [f"## {pid}  →  panels/{part_no:02d}-{pid}.png",
                  f"Attach: {', '.join(attach) if attach else 'nothing'}", "",
                  "```", prompt, "```", ""]
    out.write_text("\n".join(lines), encoding="utf-8")
    (comic / "parts" / f"part-{part_no:02d}.panel-jobs.json").write_text(
        json.dumps(jobs, indent=1, ensure_ascii=False), encoding="utf-8")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("comic_dir", type=Path)
    ap.add_argument("part", type=int)
    ap.add_argument("--write", action="store_true",
                    help="write sheet prompts (if any sheet is missing) or panel prompts")
    ap.add_argument("--ready-only", action="store_true",
                    help="with --write: also write panel prompts for panels whose sheets are all approved")
    ap.add_argument("--show", metavar="PANEL", help="print one panel's assembled prompt + state")
    ap.add_argument("--map", metavar="PANEL", help="draw a panel's camera on its location map (maps/)")
    ap.add_argument("--approve", metavar="CHAR:VERSION", action="append", default=[],
                    help="mark a reviewed reference sheet as approved, e.g. mara:2 or prop:hammer:1")
    a = ap.parse_args()
    comic = a.comic_dir
    bible = load(comic / "bible.yaml")
    ledger = load(comic / "state.yaml")
    use_sheets = bible.get("refsheets", True)

    if a.approve:
        manifest = load(comic / "refsheets.yaml")
        for spec in a.approve:
            cid, _, ver = spec.rpartition(":")
            entry = next((v for v in manifest.get(cid, []) if str(v["version"]) == ver), None)
            if not entry:
                sys.exit(f"no sheet {spec} in refsheets.yaml")
            if not (comic / entry["image"]).exists():
                sys.exit(f"{entry['image']} doesn't exist yet")
            entry["approved"] = True
            print(f"approved {cid} v{ver}")
        (comic / "refsheets.yaml").write_text(yaml.safe_dump(manifest, sort_keys=False), encoding="utf-8")

    errors, warns, entries = check(comic, a.part)
    for e in errors:
        print(f"ERROR  {e}")
    for w in warns:
        print(f"WARN   {w}")
    manifest, per_panel, pending = ({}, {}, [])
    if use_sheets and not errors:
        manifest, per_panel, pending = resolve_sheets(comic, bible, ledger, a.part, entries)
        for cid, e in pending:
            print(f"SHEET  {cid} v{e['version']} needed from {e['first_needed']} "
                  f"({'image missing' if not (comic / e['image']).exists() else 'not approved yet'})")
    if a.map:
        for pid, panel, st in entries:
            loc = bible["locations"][panel["location"]]
            if pid == a.map and loc.get("map"):
                (comic / "maps").mkdir(exist_ok=True)
                out = comic / "maps" / f"part-{a.part:02d}-{pid}.png"
                cam.draw_map(map_now(panel["location"], loc, st), out, panel.get("camera"), panel.get("positions"),
                             title=f"{a.part}/{pid} at {panel['location']}")
                print(f"wrote {out}")
    if a.show:
        for pid, panel, st in entries:
            if pid == a.show:
                p = build_prompt(bible, panel, st, refs=per_panel.get(pid, []),
                                 style_ref=panel_style_ref(comic, bible, a.part, pid, panel))
                print(f"style reference: {panel_style_ref(comic, bible, a.part, pid, panel) or 'none'}")
                print(f"\nstate: {st}\n\n{p}")
    print(f"\n{len(entries)} panel(s) assembled, {len(errors)} error(s), {len(warns)} warning(s)")
    if errors:
        sys.exit(1)
    if a.write:
        if manifest:
            (comic / "refsheets.yaml").write_text(yaml.safe_dump(manifest, sort_keys=False), encoding="utf-8")
        if pending:
            print(f"wrote {write_sheets(comic, bible, a.part, manifest, pending)}. Panel prompts "
                  f"are held back until every sheet above is generated and approved")
            if a.ready_only:   # panels whose every sheet is already approved can go ahead
                waiting = {id(e) for _, e in pending}
                ready = [en for en in entries if not any(id(e) in waiting for e in per_panel.get(en[0], []))]
                print(f"wrote {write_prompts(comic, bible, a.part, ready, per_panel)} "
                      f"for the {len(ready)} panel(s) whose sheets are all approved")
        else:
            print(f"wrote {write_prompts(comic, bible, a.part, entries, per_panel)}")


if __name__ == "__main__":
    main()
