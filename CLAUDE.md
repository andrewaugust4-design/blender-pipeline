# Notes for Claude working in this repo

- New asset = new recipe in `pipeline/assets/`, built with `build.py`. Prefer recipes over one-off
  MCP code, so assets can be rebuilt and varied (`--set seed=N`).
- Loop: build with `--render` → read `report.json` and look at `_preview.png` → adjust → rebuild.
  Don't call an asset done until its report has `"ok": true` and the preview looks right.
- Colours in recipes are sRGB 0-1 (colour-picker values); `scene.material()` converts them.
- Game assets: one joined mesh, origin at the base (`set_origin_to_base`), flat shading for
  low-poly, metres as units, stay within `META["budget_tris"]`.
- Staging (camera, lights, floor) lives in the `_stage` collection and is never exported.
- Live Blender (MCP for Blender): use it to inspect or tweak the user's open scene and to take
  viewport screenshots. Save the user's file before large changes and never delete their objects
  without asking.
- Cloud workspace: Cycles on CPU, keep previews at 512 px / 32 samples. Mac: `--engine eevee`.
