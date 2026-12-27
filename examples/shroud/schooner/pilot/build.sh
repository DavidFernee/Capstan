#!/bin/sh
# The Harbour at dusk pilot as one page, build/schooner-pilot.html.
# Capstan to C by capstanc (make build/capstanc), C to WebAssembly by Zig's compiler (pip install ziglang).
set -eu
cd "$(dirname "$0")/../../../.."; M=examples/shroud/schooner; P=$M/pilot; S=lib/shroud; mkdir -p build
./build/capstanc build --strict -o build/schooner-pilot.c $S/geom.cap $S/color.cap $S/path.cap $S/raster.cap $S/png.cap $S/ttf.cap $S/text.cap $S/theme.cap $S/view.cap $S/layout.cap $S/paint.cap $S/a11y.cap $S/ui.cap lib/std/text.cap \
  $M/dots.cap $M/kit.cap $M/things.cap $M/flags.cap $M/previews.cap $P/brush.cap $P/harbour.cap $P/living.cap $M/games/library.cap $P/games.cap $P/desk.cap $P/screen.cap $P/home.cap $P/lockers.cap $P/programs.cap $P/talk.cap $P/aldis.cap $P/sheets.cap $P/host.cap $P/web/names.cap
python3 -m ziglang cc -target wasm32-wasi -mexec-model=reactor -O2 -w -DCAP_PROGRAM_ENTRY= -I $P/web -I build -o build/schooner-pilot.wasm $P/web/door.c -Wl,--strip-all
python3 -I $P/web/faces.py assets/branding/Aldis-Tableau.png build/schooner-faces.rgb    # needs Pillow
# GAME_PAGES may name a file of the games' own addresses, kept outside the repository because they are private.
python3 -I $P/web/pack.py $P/web build/schooner-pilot.wasm $M/fonts build/schooner-faces.rgb $P/living $M/games/covers.webp "${GAME_PAGES:-}" build/schooner-pilot.html
