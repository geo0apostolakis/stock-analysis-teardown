#!/usr/bin/env bash
# Install stock-analysis-teardown (and its rated wrapper, stock-teardown-rating) as personal Claude Code skills.
# Links the skill folder into ~/.claude/skills so edits to this repo go live,
# then installs the renderer's single npm dependency (ECharts).
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
src="$here/skills/stock-analysis-teardown"
dest="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}/stock-analysis-teardown"

command -v python3 >/dev/null || { echo "python3 is required"; exit 1; }
command -v node >/dev/null || { echo "Node 22 or newer is required"; exit 1; }
node_major="$(node -p 'process.versions.node.split(".")[0]')"
if [ "$node_major" -lt 22 ]; then echo "Node 22 or newer is required (found $(node --version))"; exit 1; fi

link() {  # link <source dir> <destination>
  if [ -L "$2" ] || [ -e "$2" ]; then
    if [ "$(readlink "$2" 2>/dev/null || true)" = "$1" ]; then
      echo "Already linked: $2"
    else
      echo "Something already exists at $2. Move it away and run this again."; exit 1
    fi
  else
    ln -s "$1" "$2"
    echo "Linked $2 -> $1"
  fi
}
mkdir -p "$(dirname "$dest")"
link "$src" "$dest"
# the rated version is a thin wrapper that reuses everything above
link "$here/skills/stock-teardown-rating" "$(dirname "$dest")/stock-teardown-rating"

npm install --prefix "$src/renderer" --no-audit --no-fund --silent
echo "Renderer ready."

chrome=""
for c in "${CHROME_PATH:-}" "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
         "/Applications/Chromium.app/Contents/MacOS/Chromium" /usr/bin/google-chrome /usr/bin/chromium /usr/bin/chromium-browser; do
  if [ -n "$c" ] && [ -x "$c" ]; then chrome="$c"; break; fi
done
if [ -z "$chrome" ]; then
  echo "Note: no Chrome or Chromium found. Install one or set CHROME_PATH before rendering."
fi
if [ -z "${SEC_USER_AGENT:-}" ]; then
  echo "Tip: SEC asks for a contact in requests. Add to your shell profile:"
  echo '  export SEC_USER_AGENT="Your Name you@example.com"'
fi
echo "Done. In Claude Code, run: /stock-analysis-teardown MRVL (or /stock-teardown-rating MRVL for a Buy/Hold/Sell call and price target)"
