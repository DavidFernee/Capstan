#!/bin/sh
# Heads-up displays for three games: build/hud-wet.js, hud-solo.js and hud-rail.js, each one script with the display, its fonts and what draws it.
# Capstan to C by capstanc (make build/capstanc), C to WebAssembly by Zig's compiler (pip install ziglang).
set -eu
cd "$(dirname "$0")/../../.."; H=examples/shroud/huds; S=lib/shroud; mkdir -p build
one() {
  ./build/capstanc build --strict -o build/hud-$1.c $(echo $S/geom.cap $S/color.cap $S/path.cap $S/raster.cap $S/png.cap $S/ttf.cap $S/text.cap $S/theme.cap $S/view.cap $S/layout.cap $S/paint.cap $S/a11y.cap $S/ui.cap $S/relief.cap $S/stage.cap $S/hud.cap) $H/parts.cap $H/$1.cap $H/web/page.cap
  python3 -m ziglang cc -target wasm32-wasi -mexec-model=reactor -O2 -w -DCAP_PROGRAM_ENTRY= -I examples/shroud/menus/web -I build -DHUD="\"hud-$1.c\"" -o build/hud-$1.wasm $H/web/hud.c -Wl,--strip-all
  python3 -I $H/web/pack.py $H/web/hud.js build/hud-$1.wasm $H/fonts/$2-Latin.ttf $H/fonts/$3-Latin.ttf build/hud-$1.js
}
for m in ${1:-wet solo rail}; do case $m in
  wet) one wet BarlowCondensed-SemiBold BarlowCondensed-Medium ;;
  solo) one solo B612-Bold B612-Regular ;;
  rail) one rail Overpass-ExtraBold Overpass-SemiBold ;;
esac & jobs_="${jobs_:-} $!"; done; for j in $jobs_; do wait $j; done
