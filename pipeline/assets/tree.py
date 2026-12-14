"""Stylised low-poly tree. `seed` gives a different tree each time (for variety packs)."""
import math
import random

from .. import scene as S

META = {"kind": "game_prop", "budget_tris": 2500, "target_size_m": 3.0}


def build(seed: int = 7, height: float = 3.0, leaves=(0.27, 0.55, 0.25), bark=(0.36, 0.22, 0.13)):
    rnd = random.Random(seed)
    col = S.new_collection("tree")
    trunk_h = height * 0.45
    trunk = S.cylinder("trunk", radius=height * 0.06, depth=trunk_h, loc=(0, 0, trunk_h / 2), verts=7)
    # taper the trunk: scale the top ring
    for v in trunk.data.vertices:
        if v.co.z > 0:
            v.co.x *= 0.65
            v.co.y *= 0.65
    S.assign(trunk, S.material("Bark", bark, roughness=0.9))
    parts = [trunk]

    leaf_mats = [S.material(f"Leaves{i}", tuple(min(1, c * f) for c in leaves), roughness=0.75)
                 for i, f in enumerate((0.85, 1.0, 1.18))]
    blobs = [(0, 0, trunk_h + height * 0.18, height * 0.30)]
    for i in range(5):
        a = i / 5 * math.tau + rnd.uniform(-0.4, 0.4)
        r = height * rnd.uniform(0.13, 0.2)
        blobs.append((math.cos(a) * r, math.sin(a) * r,
                      trunk_h + height * rnd.uniform(0.02, 0.22), height * rnd.uniform(0.17, 0.24)))
    blobs.append((rnd.uniform(-.05, .05) * height, rnd.uniform(-.05, .05) * height,
                  trunk_h + height * 0.38, height * 0.2))
    for i, (x, y, z, r) in enumerate(blobs):
        b = S.ico(f"leaf{i}", radius=r, loc=(x, y, z), subdiv=1)
        for v in b.data.vertices:           # jitter for a hand-made look
            v.co += v.co.normalized() * r * rnd.uniform(-0.12, 0.12)
        b.rotation_euler = (rnd.random() * 3, rnd.random() * 3, rnd.random() * 3)
        S.assign(b, leaf_mats[i % 3])
        parts.append(b)
    for p in parts:
        S.link(p, col)
    obj = S.join(parts, "Tree")
    S.shade_flat(obj)
    S.set_origin_to_base(obj)
    return [obj]
