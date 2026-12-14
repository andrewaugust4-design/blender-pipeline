"""Low-poly wooden supply crate: a game prop, ~1 m, one mesh, game-ready origin."""
from .. import scene as S

META = {"kind": "game_prop", "budget_tris": 1500, "target_size_m": 1.0}


def build(size: float = 1.0, wood=(0.55, 0.33, 0.16), metal=(0.35, 0.36, 0.38)):
    col = S.new_collection("crate")
    h = size / 2
    plank = S.material("Wood", wood, roughness=0.8)
    trim = S.material("WoodDark", tuple(c * 0.6 for c in wood), roughness=0.85)
    iron = S.material("Iron", metal, roughness=0.45, metallic=0.9)

    body = S.bevel(S.cube("body", (size * 0.94,) * 3, (0, 0, h)), width=size * 0.015, segments=1)
    S.assign(body, plank)
    parts = [body]

    # frame edges along the 12 cube edges
    t = size * 0.09
    for x in (-1, 1):
        for y in (-1, 1):
            parts.append(S.assign(S.cube("post", (t, t, size), (x * (h - t / 2), y * (h - t / 2), h)), trim))
    for z in (t / 2, size - t / 2):
        for x in (-1, 1):
            parts.append(S.assign(S.cube("rail", (t, size, t), (x * (h - t / 2), 0, z)), trim))
        for y in (-1, 1):
            parts.append(S.assign(S.cube("rail", (size, t, t), (0, y * (h - t / 2), z)), trim))

    # diagonal brace on the two visible faces
    import math
    diag = math.sqrt(2) * size * 0.82
    for y, sgn in ((-1, 1), (1, -1)):
        parts.append(S.assign(S.cube("brace", (diag, t * 0.7, t * 0.9),
                                     (0, y * (h + 0.001), h), (0, sgn * math.radians(45), 0)), trim))
    for x, sgn in ((-1, 1), (1, -1)):
        parts.append(S.assign(S.cube("brace", (t * 0.7, diag, t * 0.9),
                                     (x * (h + 0.001), 0, h), (sgn * math.radians(45), 0, 0)), trim))

    # metal corner caps
    c = t * 1.25
    for x in (-1, 1):
        for y in (-1, 1):
            for z in (0, 1):
                parts.append(S.assign(S.cube("cap", (c, c, c), (x * (h - c / 2 + 0.005), y * (h - c / 2 + 0.005),
                                                               z * size + (c / 2 - 0.005 if z == 0 else -c / 2 + 0.005))), iron))
    for p in parts:
        S.link(p, col)
    obj = S.join(parts, "Crate")
    S.apply_modifiers(obj)
    S.shade_flat(obj)
    S.set_origin_to_base(obj)
    return [obj]
