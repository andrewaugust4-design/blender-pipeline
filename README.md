# blender-pipeline

Claude builds 3D assets from code: **model → automatic checks → `.glb` + `.blend` + preview render**.
It runs headless in Claude's cloud workspace (`pip install bpy`) or with Blender on your Mac,
and connects to your live Blender session through MCP for interactive work.

![sample renders](docs/previews.png)

| Recipe | What it makes |
|---|---|
| `crate` | Low-poly wooden supply crate, ~1 m, one mesh, origin at the base (game-ready) |
| `tree` | Stylised low-poly tree. `--set seed=N` gives a new variation |
| `sticker_mockup` | Your sticker design, die-cut with a white border, on a laptop lid |

## Mac setup (about 5 minutes, once)

```bash
git clone https://github.com/andrewaugust4-design/blender-pipeline.git ~/blender-pipeline
cd ~/blender-pipeline
bash mac/setup_mac.sh
```

The script:
1. Checks for Blender in `/Applications` (offers `brew install --cask blender` if Homebrew is present).
2. Installs `uv` with its official installer if it is missing.
3. Runs `uvx mcp-for-blender setup`. **Pick Claude Desktop** when it asks. This adds a `blender`
   entry to Claude Desktop's config (keeping a `.bak`) and installs and enables the Blender add-on.
4. Writes the full `uvx` path into that entry, because apps opened from the Dock don't see your
   shell `PATH` (the usual cause of `spawn uvx ENOENT`).
5. Builds and renders the crate with your Blender as a smoke test.

Then quit Claude Desktop with Cmd+Q, reopen it, and open Blender. You'll be asked to approve
the macOS security prompts and Claude's tool permissions. Claude can't approve those for you.

## Using it

```bash
# Mac (Blender app)
/Applications/Blender.app/Contents/MacOS/Blender -b -P build.py -- crate tree --render --engine eevee

# Anywhere with `pip install bpy`
python build.py --list
python build.py tree --set seed=4 --set height=4 --name tree_tall --render
python build.py sticker_mockup --image ~/Desktop/design.png --render --res 1200
```

Each build writes `out/<name>/` containing `<name>.glb` (for game engines and three.js),
`<name>.blend`, `<name>_preview.png` and `report.json`. The report holds the triangle count,
size and materials, plus any failed checks (over budget, wrong scale, no materials).

## Adding a recipe

Create `pipeline/assets/<name>.py` with a `META` dict and a `build(**params)` function that
returns the objects to export. See `crate.py`. Helpers for materials, primitives, origins,
staging, rendering and export are in `pipeline/scene.py`.

## Safety note

MCP for Blender lets Claude run Python inside your Blender, which means it can run code on your
Mac. Keep it on `localhost` (the default). If you want Blender to check scripts before they run,
add `"env": {"BLENDER_MCP_SAFE_MODE": "1"}` to the `blender` entry in Claude Desktop's config.
Save your `.blend` before long sessions.
