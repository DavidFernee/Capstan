#!/bin/sh
# The Harbour at dusk pilot as one page, build/schooner-pilot.html.
# Capstan to C by capstanc (make build/capstanc), C to WebAssembly by Zig's compiler (pip install ziglang).
set -eu
cd "$(dirname "$0")/../../../.."; M=examples/shroud/schooner; P=$M/pilot; S=lib/shroud; W=lib/mainmast; H=lib/halyard; mkdir -p build
# Once for fine screens, two dots to a point, and once for plain ones; the page picks. dots.cap is all that differs.
sed 's/DOTS = 2;/DOTS = 1;/' $M/dots.cap > build/dots.cap
for n in 2 1; do
dots=$M/dots.cap; if [ $n = 1 ]; then dots=build/dots.cap; fi
./build/capstanc build --strict -o build/schooner-pilot-$n.c $S/geom.cap $S/color.cap $S/path.cap $S/raster.cap $S/png.cap $S/ttf.cap $S/text.cap $S/theme.cap $S/view.cap $S/layout.cap $S/paint.cap $S/a11y.cap $S/ui.cap lib/std/text.cap \
  $H/picture.cap $H/inflate.cap $H/png_read.cap $H/jpeg_read.cap $H/gif_read.cap $H/still.cap $W/names.cap $W/entities.cap $W/html.cap $W/tree.cap $W/foreign.cap $W/css.cap $W/style.cap $W/values.cap $W/ours.cap $W/flow.cap $W/address.cap $W/pictures.cap $W/trusted.cap $W/page.cap \
  $dots $M/quick.cap $M/kit.cap $M/things.cap $M/flags.cap $M/previews.cap $M/icons.cap $M/badges.cap $P/brush.cap $P/harbour.cap $P/living.cap $P/desk.cap $P/papers.cap $P/menu.cap $P/screen.cap $P/home.cap $P/lockers.cap $P/programs.cap $P/talk.cap $P/aldis.cap $P/signals.cap $P/sheets.cap $P/web_rules.cap $P/web.cap $P/site.cap $P/host.cap $P/web/names.cap
python3 -m ziglang cc -target wasm32-wasi -mexec-model=reactor -O2 -w -DCAP_PROGRAM_ENTRY= -DPILOT_C="\"schooner-pilot-$n.c\"" -I $P/web -I build -o build/schooner-pilot-$n.wasm $P/web/door.c -Wl,--strip-all -Wl,-z,stack-size=16777216
done
python3 -I $P/web/faces.py assets/branding/Aldis-Tableau.png build/schooner-faces.rgb    # needs Pillow
# The pages Mainmast can open: the made-up sites, and Capstan's own as it is built from spec/.
rm -rf build/pages && cp -r $P/sites build/pages && python3 -I tools/site/build.py --out build/pages/davidfernee.github.io/Capstan > build/pages.log
python3 -I $P/web/pack.py $P/web build/schooner-pilot-2.wasm build/schooner-pilot-1.wasm $M/fonts build/schooner-faces.rgb $P/living build/pages $W/fonts build/schooner-pilot.html
