#!/bin/sh
# The Harbour at dusk pilot as one page, build/schooner-pilot.html.
# Capstan to C by capstanc (make build/capstanc), C to WebAssembly by Zig's compiler (pip install ziglang).
set -eu
cd "$(dirname "$0")/../../../.."; M=examples/shroud/schooner; P=$M/pilot; S=lib/shroud; mkdir -p build
rm -f build/schooner-pilot-?.wasm build/anchor-check.wasm build/anchor-tidy.wasm    # so that a part that fails is missed, and stops this
# Once for fine screens, two dots to a point, and once for plain ones; the page picks. dots.cap is all that differs.
sed 's/DOTS = 2;/DOTS = 1;/' $M/dots.cap > build/dots.cap
for n in 2 1; do (
dots=$M/dots.cap; if [ $n = 1 ]; then dots=build/dots.cap; fi
./build/capstanc build --strict -o build/schooner-pilot-$n.c $S/geom.cap $S/color.cap $S/path.cap $S/raster.cap $S/png.cap $S/ttf.cap $S/text.cap $S/theme.cap $S/view.cap $S/layout.cap $S/paint.cap $S/a11y.cap $S/ui.cap lib/std/text.cap lib/mate/helpers.cap lib/anchor/document.cap lib/anchor/insight.cap lib/anchor/known.cap lib/anchor/library.cap lib/anchor/complete.cap lib/anchor/design.cap lib/anchor/shown.cap \
  $dots $M/quick.cap $M/words.cap $M/kit.cap $M/things.cap $M/flags.cap $M/previews.cap $M/icons.cap $M/badges.cap $P/brush.cap $P/harbour.cap $P/living.cap $P/facts.cap $P/desk.cap $P/papers.cap $P/menu.cap $P/screen.cap $P/home.cap $P/lockers.cap $P/programs.cap $P/talk.cap $P/aldis.cap $P/anchor_sample.cap $P/studio.cap $P/anchor_rules.cap $P/anchor.cap $P/signals.cap $P/sheets.cap $P/host.cap $P/web/names.cap
python3 -m ziglang cc -target wasm32-wasi -mexec-model=reactor -O2 -w -DCAP_PROGRAM_ENTRY= -DPILOT_C="\"schooner-pilot-$n.c\"" -I $P/web -I build -o build/schooner-pilot-$n.wasm $P/web/door.c -Wl,--strip-all
) & done; wait
# Capstan's own language server and formatter, as they are, for Anchor.
C="compiler/ast.cap compiler/lexer.cap compiler/parser.cap compiler/checker.cap compiler/ranges.cap compiler/codegen.cap compiler/seachest_embed.cap lib/seachest/sha256.cap compiler/seachest_pin.cap compiler/privileged_pin.cap build/privileged_table.cap compiler/authority_production.cap"
./build/capstanc build -o build/anchor-check.c $C tools/lsp.cap
./build/capstanc build -o build/anchor-tidy.c tools/fmt.cap
for n in check tidy; do python3 -m ziglang cc -target wasm32-wasi -mexec-model=reactor -O2 -w -Wl,-z,stack-size=8388608 -DCAP_PROGRAM_ENTRY= -DCOMPILER_C="\"anchor-$n.c\"" -I $P/web -I build -o build/anchor-$n.wasm $P/web/compiler.c -Wl,--strip-all & done; wait
python3 -I $P/web/faces.py assets/branding/Aldis-Tableau.png build/schooner-faces.rgb    # needs Pillow
python3 -I $P/web/pack.py $P/web build/schooner-pilot-2.wasm build/schooner-pilot-1.wasm $M/fonts build/schooner-faces.rgb $P/living build/anchor-check.wasm build/anchor-tidy.wasm lib/std build/schooner-pilot.html
