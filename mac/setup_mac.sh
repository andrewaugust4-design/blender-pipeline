#!/bin/bash
# One-time Mac setup: connects Blender to Claude Desktop through MCP for Blender.
#   bash mac/setup_mac.sh
# Safe to run again; it skips what is already done.
set -euo pipefail

BLENDER_APP="/Applications/Blender.app"
BLENDER_BIN="$BLENDER_APP/Contents/MacOS/Blender"
CONFIG="$HOME/Library/Application Support/Claude/claude_desktop_config.json"
REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"

say() { printf "\n\033[1m==> %s\033[0m\n" "$1"; }

# 1. Blender ------------------------------------------------------------------
say "Checking for Blender"
if [ -x "$BLENDER_BIN" ]; then
  "$BLENDER_BIN" --version 2>/dev/null | head -1
else
  echo "Blender is not in /Applications."
  if command -v brew >/dev/null 2>&1; then
    read -r -p "Install it now with Homebrew (brew install --cask blender)? [y/N] " yn
    if [[ "$yn" =~ ^[Yy]$ ]]; then brew install --cask blender; fi
  fi
  if [ ! -x "$BLENDER_BIN" ]; then
    echo "Download Blender from https://www.blender.org/download/ , drag it to Applications,"
    echo "open it once (approve the macOS prompt), then run this script again."
    exit 1
  fi
fi

# 2. uv (runs the MCP server) -------------------------------------------------
say "Checking for uv"
export PATH="$HOME/.local/bin:$PATH"
if ! command -v uvx >/dev/null 2>&1; then
  echo "Installing uv with its official installer..."
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
fi
UVX="$(command -v uvx)"
echo "uvx: $UVX"

# 3. MCP for Blender: Claude Desktop entry + Blender add-on ------------------
say "Running MCP for Blender setup (choose Claude Desktop when it asks)"
"$UVX" mcp-for-blender setup

# 4. Claude Desktop is launched from the Dock and does not see your shell PATH,
#    so point its "blender" entry at uvx's full path (avoids 'spawn uvx ENOENT').
say "Pinning the full uvx path in Claude Desktop's config"
if [ -f "$CONFIG" ]; then
  cp "$CONFIG" "$CONFIG.pre-pipeline.bak"
  UV="$(dirname "$UVX")/uv"
  "$UV" run --no-project python - "$CONFIG" "$UVX" <<'PY'
import json, sys
path, uvx = sys.argv[1], sys.argv[2]
cfg = json.load(open(path))
srv = cfg.setdefault("mcpServers", {}).setdefault("blender", {"args": ["mcp-for-blender"]})
srv["command"] = uvx
json.dump(cfg, open(path, "w"), indent=2)
print("blender ->", uvx, " ".join(srv.get("args", [])))
PY
else
  echo "No Claude Desktop config found at: $CONFIG"
  echo "Open Claude Desktop once, then run this script again."
fi

# 5. Smoke test: build one asset with your Blender ----------------------------
say "Test build with your Blender"
"$BLENDER_BIN" -b -P "$REPO_DIR/build.py" -- crate --render --engine eevee --res 512 \
  2>&1 | grep -E "^\[(OK |WARN)\]|Error" || true
echo "Preview: $REPO_DIR/out/crate/crate_preview.png"
open "$REPO_DIR/out/crate" 2>/dev/null || true

say "Done. Last steps:"
cat <<'TXT'
  1. Quit Claude Desktop completely (Cmd+Q) and open it again.
  2. Open Blender. In the 3D viewport press N, open the "MCP for Blender" tab
     and make sure the server is running (it normally starts by itself).
  3. In Claude, ask: "Check that you can see my Blender scene."
TXT
