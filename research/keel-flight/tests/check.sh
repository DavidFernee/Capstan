#!/bin/sh
# Builds First Solo's picture on the shared renderer and draws it in the game's own page:  tests/check.sh PAGE [OUT]      PAGE is the built page. It needs what web/make_draw.sh and tests/page.mjs need.
set -e
here=$(cd "$(dirname "$0")" && pwd); [ $# -gt 0 ] || { echo "say where the game's built page is"; exit 2; }
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
"$here/../web/make_draw.sh" "$work/draw.wasm" > "$work/said" 2>&1 || { cat "$work/said"; echo "FAIL: it does not build"; exit 1; }
node "$here/page.mjs" "$1" "$work/draw.wasm" $2
