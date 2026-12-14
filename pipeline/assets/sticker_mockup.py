"""Product mockup: your sticker design, die-cut with a white border, on a laptop lid.

    python build.py sticker_mockup --image path/to/design.png

Use a PNG with a transparent background. With no --image a placeholder design is drawn.
Everything runs on Blender's bundled numpy, so it works in Blender on the Mac too.
"""
import math
import os
import tempfile

import bpy
import numpy as np

from .. import scene as S

META = {"kind": "mockup", "budget_tris": 20000, "render_only": True,
        "camera": {"angle_deg": 20, "elevation_deg": 55, "margin": 1.05,
                   "floor_color": (0.45, 0.30, 0.19)}}


def _placeholder(n=512):
    """A simple badge: orange disc with a cream star, transparent outside."""
    y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1
    r, a = np.hypot(x, y), np.arctan2(y, x)
    rgba = np.zeros((n, n, 4), np.float32)
    disc = r < 0.8
    rgba[disc] = (0.95, 0.45, 0.15, 1)
    star_r = 0.28 + 0.27 * (0.5 + 0.5 * np.cos(5 * (a + math.pi / 2)))
    rgba[(r < star_r) & disc] = (1.0, 0.93, 0.78, 1)
    rgba[(r > 0.72) & disc] = (0.55, 0.2, 0.08, 1)
    return rgba


def _load(path, max_px=768):
    img = bpy.data.images.load(os.path.abspath(path))
    w, h = img.size
    if max(w, h) > max_px:
        s = max_px / max(w, h)
        img.scale(max(1, int(w * s)), max(1, int(h * s)))
        w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)


def _die_cut(rgba, border_frac=0.035):
    """Add a padded white die-cut border around the opaque pixels."""
    h, w, _ = rgba.shape
    pad = int(max(h, w) * border_frac) + 2
    big = np.zeros((h + 2 * pad, w + 2 * pad, 4), np.float32)
    big[pad:pad + h, pad:pad + w] = rgba
    solid = big[..., 3] > 0.5
    grown = solid.copy()
    rr = pad - 2
    for dy in range(-rr, rr + 1):
        for dx in range(-rr, rr + 1):
            if dx * dx + dy * dy <= rr * rr:
                grown |= np.roll(np.roll(solid, dy, 0), dx, 1)
    out = big.copy()
    a = big[..., 3:4]
    out[..., :3] = big[..., :3] * a + (1 - a) * 1.0          # composite art over white
    out[..., 3] = grown.astype(np.float32)
    return out


def _to_image(rgba, name):
    h, w, _ = rgba.shape
    img = bpy.data.images.new(name, w, h, alpha=True)
    img.pixels.foreach_set(rgba.ravel())
    path = os.path.join(tempfile.gettempdir(), f"{name}.png")
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    return path, w / h


def build(image: str = "", sticker_width: float = 0.11, lid=(0.42, 0.43, 0.46)):
    col = S.new_collection("mockup")
    art = _load(image) if image else _placeholder()
    path, aspect = _to_image(_die_cut(art), "sticker_diecut")

    # laptop lid: 30 x 21 cm aluminium slab with rounded corners
    W, D, T = 0.30, 0.21, 0.008
    body = S.cube("Lid", (W, D, T), (0, 0, T / 2))
    m = body.modifiers.new("Round", "BEVEL")
    m.width, m.segments, m.limit_method = 0.012, 6, "ANGLE"
    S.apply_modifiers(body)
    S.shade_smooth(body)
    S.assign(body, S.material("Aluminium", lid, roughness=0.55, metallic=1.0))

    sw = sticker_width
    sh = sw / aspect
    st = S.plane("Sticker", 1, loc=(W * 0.12, -D * 0.08, T + 0.0004), rot=(0, 0, math.radians(-8)))
    st.scale = (sw, sh, 1)
    bpy.ops.object.transform_apply(scale=True)
    S.assign(st, S.material("StickerVinyl", (1, 1, 1), roughness=0.25, image=path, alpha_from_image=True))
    # thin vinyl thickness so the edge catches light
    sol = st.modifiers.new("Thickness", "SOLIDIFY")
    sol.thickness = 0.0003
    S.apply_modifiers(st)

    for o in (body, st):
        S.link(o, col)
    return [body, st]
