"""Location maps and camera placement.

A location can carry a simple top-down map: landmarks with positions in metres
(x grows east/right, y grows north/up) and named viewpoints. A panel then places
its camera on that map instead of describing it in words:

    camera: {at: treehouse_window, look_at: house, lens: wide, height: high}
    positions: {lee: [21, 8]}            # optional, map coordinates or a landmark

From that, what is in frame, where (left/centre/right, foreground/middle/background),
and what must NOT be drawn (anything behind the camera, or the structure the
camera is inside) are computed, so every panel shot from the same spot agrees on
left and right, and a camera inside the treehouse never shows the treehouse.
"""
import math

HALF_FOV = {"tele": 15, "normal": 30, "wide": 45}     # half the horizontal view angle, degrees
MAX_MAP_PX = 4000                                     # longest side of a drawn map, px (image APIs refuse huge files)
HEIGHTS = {"eye": "eye-level", "low": "low angle, camera near the ground looking up",
           "high": "high angle looking down", "overhead": "steep overhead view looking down"}


class MapError(ValueError):
    pass


def _landmark_points(lm):
    """Sample points that stand for a landmark: a point, a rectangle, or a polyline."""
    if "line" in lm:
        pts = []
        line = lm["line"]
        for (x1, y1), (x2, y2) in zip(line, line[1:]):
            n = max(1, int(math.hypot(x2 - x1, y2 - y1)))
            pts += [(x1 + (x2 - x1) * i / n, y1 + (y2 - y1) * i / n) for i in range(n + 1)]
        return pts
    x, y = lm["at"]
    if "size" in lm:
        w, h = lm["size"]
        return [(x + dx * w / 2, y + dy * h / 2) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
    return [(x, y)]


def _centre(lm):
    pts = _landmark_points(lm)
    return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))


def resolve(map_, ref):
    """A map reference: [x, y], a viewpoint name, or a landmark name -> (point, viewpoint|None)."""
    if isinstance(ref, (list, tuple)) and len(ref) == 2:
        return (float(ref[0]), float(ref[1])), None
    vps, lms = map_.get("viewpoints") or {}, map_.get("landmarks") or {}
    if ref in vps:
        return tuple(vps[ref]["at"]), vps[ref]
    if ref in lms:
        return _centre(lms[ref]), None
    raise MapError(f"'{ref}' is not a viewpoint, landmark or [x, y] on this map")


def _angle(d, v):
    """Signed angle from view direction d to vector v, degrees; positive = left of frame (y up)."""
    cross = d[0] * v[1] - d[1] * v[0]
    dot = d[0] * v[0] + d[1] * v[1]
    return math.degrees(math.atan2(cross, dot))


def _place(angle, dist, half, scale=1.0):
    """scale shrinks the depth bands for small spaces (a 2 m treehouse: depth_scale 0.25)."""
    side = "left" if angle > half / 3 else "right" if angle < -half / 3 else "centre"
    depth = "foreground" if dist < 3 * scale else "middle ground" if dist < 10 * scale else "background"
    return side, depth


def analyse(map_, camera, positions=None):
    """Return a dict: camera text, in-frame landmarks, hidden landmarks, placed characters."""
    if not camera.get("at") or not camera.get("look_at"):
        raise MapError("camera needs 'at' and 'look_at'")
    c, vp = resolve(map_, camera["at"])
    t, _ = resolve(map_, camera["look_at"])
    d = (t[0] - c[0], t[1] - c[1])
    if math.hypot(*d) < 1e-6:
        raise MapError("camera 'at' and 'look_at' are the same point")
    lens = camera.get("lens", "normal")
    if lens not in HALF_FOV:
        raise MapError(f"lens must be one of {', '.join(HALF_FOV)}")
    half = HALF_FOV[lens]
    scale = float(map_.get("depth_scale", 1.0))
    lms = map_.get("landmarks") or {}
    # Whatever the camera is inside (and whatever holds that) can't be in its own picture.
    hosts = set()
    if vp and vp.get("inside"):
        hosts.add(vp["inside"])
        hosts |= {n for n, lm in lms.items() if vp["inside"] in (lm.get("contains") or [])}

    visible, hidden = [], []
    for name, lm in lms.items():
        desc = lm.get("desc", name.replace("_", " "))
        if name in hosts:
            hidden.append((name, desc, "the camera is in it"))
            continue
        hits = []
        for p in _landmark_points(lm):
            v = (p[0] - c[0], p[1] - c[1])
            dist = math.hypot(*v)
            if dist < 0.3 * scale:
                continue
            a = _angle(d, v)
            if abs(a) <= half:
                hits.append((a, dist))
        if hits:
            a = sum(h[0] for h in hits) / len(hits)
            side, depth = _place(a, min(h[1] for h in hits), half, scale)
            visible.append((name, desc, side, depth))
        else:
            cx, cy = _centre(lm)
            a = _angle(d, (cx - c[0], cy - c[1]))
            where = "behind the camera" if abs(a) > 100 else f"out of frame to the {'left' if a > 0 else 'right'}"
            hidden.append((name, desc, where))

    placed = []
    for who, ref in (positions or {}).items():
        p, _ = resolve(map_, ref)
        v = (p[0] - c[0], p[1] - c[1])
        a, dist = _angle(d, v), math.hypot(*v)
        if abs(a) > half:
            placed.append((who, None, None, f"out of frame ({'left' if a > 0 else 'right'})"))
        else:
            side, depth = _place(a, dist, half, scale)
            placed.append((who, side, depth, None))

    where = vp.get("desc") if vp else f"camera standing at the {camera['at'].replace('_', ' ')}" \
        if isinstance(camera["at"], str) else "camera"
    _, look_vp = resolve(map_, camera["look_at"])
    target = camera["look_at"]
    target_desc = (lms[target].get("desc", target.replace("_", " ")) if isinstance(target, str) and target in lms
                   else look_vp.get("desc") if look_vp else "the marked spot")
    framing = vp.get("frame") if vp else None
    return {"where": where, "target": target_desc, "height": HEIGHTS.get(camera.get("height", "eye"), ""),
            "lens": lens, "framing": framing, "visible": visible, "hidden": hidden, "placed": placed}


def camera_text(result, char_names):
    """The prompt sentences for a computed camera."""
    out = [f"Camera: {result['where']}, looking toward {result['target']}"
           + (f", {result['height']}" if result["height"] else "")
           + (", wide-angle lens" if result["lens"] == "wide" else ", telephoto lens" if result["lens"] == "tele" else "")]
    if result["framing"]:
        out.append(f"Foreground framing: {result['framing']}")
    if result["visible"]:
        out.append("In frame: " + "; ".join(f"{desc} ({depth}, {side})"
                                            for _, desc, side, depth in result["visible"]))
    if result["hidden"]:
        out.append("NOT in the picture: " + "; ".join(f"{desc} ({why})" for _, desc, why in result["hidden"]))
    people = [f"{char_names.get(w, w)} in the {depth}, {side} of frame"
              for w, side, depth, off in result["placed"] if not off]
    if people:
        out.append("Placement: " + "; ".join(people))
    return out


def draw_map(map_, path, camera=None, positions=None, title=None):
    """Top-down plan as a PNG: landmarks, viewpoints, and optionally a camera's view cone."""
    from PIL import Image, ImageDraw, ImageFont
    W, H = map_["size"]
    # px per metre: at least 40 so small rooms stay legible, but the long side never past MAX_MAP_PX
    # (a 2000 m valley at 40 px/m came out 80080 px wide and the image API refused it).
    s = min(max(40, 900 / max(W, H)), MAX_MAP_PX / max(W, H))
    pad = 40
    img = Image.new("RGB", (int(W * s + 2 * pad), int(H * s + 2 * pad)), "white")
    d = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=14)
    P = lambda x, y: (pad + x * s, pad + (H - y) * s)       # y up on the map, down in the image
    d.rectangle([P(0, H), P(W, 0)], outline=(180, 180, 180))
    # big areas first, then lines and points on top, so a valley floor never hides the beck across it
    lms = sorted((map_.get("landmarks") or {}).items(),
                 key=lambda kv: (0, -kv[1]["size"][0] * kv[1]["size"][1]) if "size" in kv[1] and "line" not in kv[1]
                 else (1, 0) if "line" in kv[1] else (2, 0))
    for name, lm in lms:
        if "line" in lm:
            d.line([P(*p) for p in lm["line"]], fill=(110, 80, 50), width=4)
            mid = lm["line"][len(lm["line"]) // 2]
            d.text(P(*mid), name, fill=(110, 80, 50), font=font)
        elif "size" in lm:
            x, y = lm["at"]
            w, h = lm["size"]
            d.rectangle([P(x - w / 2, y + h / 2), P(x + w / 2, y - h / 2)], fill=(225, 230, 240),
                        outline=(60, 70, 90), width=2)
            d.text(P(x, y), name, fill=(30, 30, 30), font=font, anchor="mm")
        else:
            x, y = lm["at"]
            r = lm.get("radius", 0.6) * s
            cx, cy = P(x, y)
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(215, 235, 210), outline=(60, 110, 60), width=2)
            d.text((cx, cy + r + 8), name, fill=(30, 30, 30), font=font, anchor="mm")
    for name, vp in (map_.get("viewpoints") or {}).items():
        cx, cy = P(*vp["at"])
        d.polygon([(cx, cy - 7), (cx + 7, cy + 6), (cx - 7, cy + 6)], fill=(200, 60, 60))
        d.text((cx + 9, cy - 9), name, fill=(200, 60, 60), font=font)
    if camera:
        c, _ = resolve(map_, camera["at"])
        t, _ = resolve(map_, camera["look_at"])
        half = math.radians(HALF_FOV[camera.get("lens", "normal")])
        base = math.atan2(t[1] - c[1], t[0] - c[0])
        reach = max(W, H) * 1.5
        cone = [P(*c)] + [P(c[0] + reach * math.cos(base + k * half), c[1] + reach * math.sin(base + k * half))
                          for k in (-1, 1)]
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(overlay).polygon(cone, fill=(255, 170, 0, 70), outline=(230, 120, 0, 255))
        img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
        d = ImageDraw.Draw(img)
    for who, ref in (positions or {}).items():
        p, _ = resolve(map_, ref)
        cx, cy = P(*p)
        d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=(40, 90, 200))
        d.text((cx + 8, cy), who, fill=(40, 90, 200), font=font, anchor="lm")
    if title:
        d.text((pad, 10), title, fill=(0, 0, 0), font=font)
    img.save(path)
    return path
