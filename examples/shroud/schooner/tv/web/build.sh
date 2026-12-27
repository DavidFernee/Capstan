#!/bin/sh
# The television as one page, build/schooner-tv.html.
# Capstan to C by capstanc (make build/capstanc), C to WebAssembly by Zig's compiler (pip install ziglang).
set -eu
cd "$(dirname "$0")/../../../../.."; M=examples/shroud/schooner; S=lib/shroud; mkdir -p build
./build/capstanc build --strict -o build/schooner-tv-web.c $S/geom.cap $S/color.cap $S/path.cap $S/raster.cap $S/png.cap $S/ttf.cap $S/text.cap $S/theme.cap $S/view.cap $S/layout.cap $S/paint.cap $S/a11y.cap $S/ui.cap \
  $M/dots.cap $M/kit.cap $M/flags.cap $M/pilot/brush.cap $M/pilot/harbour.cap $M/games/library.cap $M/tv/marks.cap $M/tv/art.cap $M/tv/stock.cap $M/tv/mate.cap $M/tv/tv.cap $M/tv/screens.cap $M/tv/games.cap $M/tv/web/names.cap
python3 -m ziglang cc -target wasm32-wasi -mexec-model=reactor -O2 -w -DCAP_PROGRAM_ENTRY= -I $M/pilot/web -I build -o build/schooner-tv.wasm $M/tv/web/door.c -Wl,--strip-all
# GAME_PAGES may name a file of the games' own addresses, kept outside the repository because they are private.
python3 -I $M/tv/web/pack.py $M/tv/web build/schooner-tv.wasm $M/fonts $M/games/covers.webp "${GAME_PAGES:-}" build/schooner-tv.html
