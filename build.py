#!/usr/bin/env python3
"""Build one or more assets: model -> checks -> .glb + .blend + preview render.

Run it either way:
    python build.py crate tree --render              # with `pip install bpy`
    blender -b -P build.py -- crate tree --render    # with the Blender app (Mac: see README)

Examples:
    python build.py --list
    python build.py tree --set seed=3 --set height=4 --name tree_tall --render
    python build.py sticker_mockup --image ~/Desktop/fox.png --render --res 1200
"""
import argparse
import ast
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from pipeline import scene as S          # noqa: E402
from pipeline import assets               # noqa: E402


def parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("assets", nargs="*", help="asset recipe names (see --list)")
    p.add_argument("--list", action="store_true", help="list available asset recipes")
    p.add_argument("--set", action="append", default=[], metavar="KEY=VALUE",
                   help="pass a parameter to the recipe, e.g. --set seed=4")
    p.add_argument("--image", help="image for recipes that take one (sticker_mockup)")
    p.add_argument("--name", help="output name (default: recipe name)")
    p.add_argument("--out", default=os.path.join(HERE, "out"), help="output folder")
    p.add_argument("--render", action="store_true", help="render a preview PNG")
    p.add_argument("--engine", choices=["cycles", "eevee"], default="cycles")
    p.add_argument("--res", type=int, default=768)
    p.add_argument("--samples", type=int, default=48)
    p.add_argument("--no-blend", action="store_true", help="skip saving the .blend file")
    return p.parse_args(argv)


def value(v):
    try:
        return ast.literal_eval(v)
    except (ValueError, SyntaxError):
        return v


def check(meta, st):
    """Simple automatic quality gates. Failures are reported, not fatal."""
    issues = []
    budget = meta.get("budget_tris")
    if budget and st["triangles"] > budget:
        issues.append(f"over triangle budget: {st['triangles']} > {budget}")
    target = meta.get("target_size_m")
    if target:
        biggest = max(st["size_m"])
        if not (target * 0.5 <= biggest <= target * 2):
            issues.append(f"size {biggest} m is far from target {target} m")
    if not st["materials"]:
        issues.append("no materials assigned")
    return issues


def build_one(recipe, a):
    mod = assets.get(recipe)
    meta = getattr(mod, "META", {})
    params = dict(kv.split("=", 1) for kv in a.set)
    params = {k: value(v) for k, v in params.items()}
    if a.image:
        params["image"] = os.path.expanduser(a.image)
    name = a.name or recipe
    outdir = os.path.join(a.out, name)
    t0 = time.time()

    S.reset_scene()
    objs = mod.build(**params)
    st = S.stats(objs)
    issues = check(meta, st)
    files = {}
    if not meta.get("render_only"):
        files["glb"] = S.export_glb(os.path.join(outdir, f"{name}.glb"), objs)
    cam = meta.get("camera", {})
    S.stage_studio(objs, **cam)
    if not a.no_blend:
        files["blend"] = S.save_blend(os.path.join(outdir, f"{name}.blend"))
    if a.render:
        S.configure_render(a.engine, a.res, a.samples)
        files["preview"] = S.render(os.path.join(outdir, f"{name}_preview.png"))

    report = {"recipe": recipe, "name": name, "params": params, "stats": st,
              "issues": issues, "ok": not issues, "files": files,
              "seconds": round(time.time() - t0, 1)}
    with open(os.path.join(outdir, "report.json"), "w") as f:
        json.dump(report, f, indent=2)
    flag = "OK " if not issues else "WARN"
    print(f"[{flag}] {name}: {st['triangles']} tris, size {st['size_m']} m, "
          f"{report['seconds']}s -> {outdir}")
    for i in issues:
        print(f"       - {i}")
    return report


def main():
    a = parse()
    if a.list or not a.assets:
        for n in assets.names():
            doc = (assets.get(n).__doc__ or "").strip().splitlines()[0]
            print(f"  {n:16} {doc}")
        return 0
    reports = [build_one(r, a) for r in a.assets]
    return 0 if all(r["ok"] for r in reports) else 1


if __name__ == "__main__":
    code = main()
    if sys.argv[0].endswith("build.py"):   # plain Python; inside Blender let it exit itself
        sys.exit(code)
