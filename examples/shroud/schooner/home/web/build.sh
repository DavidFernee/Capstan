#!/bin/sh
# The house as one page, build/schooner-home.html.
# Capstan to C by capstanc (make build/capstanc), C to WebAssembly by Zig's compiler (pip install ziglang).
set -eu
cd "$(dirname "$0")/../../../../.."; M=examples/shroud/schooner; S=lib/shroud; mkdir -p build
./build/capstanc build --strict -o build/schooner-home-web.c $S/geom.cap $S/color.cap $S/path.cap $S/raster.cap $S/png.cap $S/ttf.cap $S/text.cap $S/theme.cap $S/view.cap $S/layout.cap $S/paint.cap $S/a11y.cap $S/ui.cap \
  $M/dots.cap $M/kit.cap $M/flags.cap $M/pilot/brush.cap $M/pilot/harbour.cap $M/tv/marks.cap lib/home/house.cap $M/home/stock.cap $M/home/home.cap $M/home/house.cap $M/home/screens.cap $M/home/web/names.cap
python3 -m ziglang cc -target wasm32-wasi -mexec-model=reactor -O2 -w -DCAP_PROGRAM_ENTRY= -I $M/pilot/web -I build -o build/schooner-home.wasm $M/home/web/door.c -Wl,--strip-all
python3 -I $M/home/web/pack.py $M/home/web build/schooner-home.wasm $M/fonts build/schooner-home.html
