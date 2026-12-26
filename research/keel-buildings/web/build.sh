#!/bin/sh
# Breaking buildings for a browser: Capstan to C by capstanc, C to WebAssembly by Zig's compiler (pip install ziglang==0.13.0). Leaves the whole page in build/page.
#   research/keel-buildings/web/build.sh ; node research/keel-buildings/web/time.mjs          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../../.."; . research/keel-buildings/sources.sh; B=$H/build/web; mkdir -p "$B" "$H/build/page"
build/capstanc build -o "$B/buildings.c" $ENGINE $HOUSES "$H/lib/trial.cap" "$H/web/crash_web.cap"
python3 -m ziglang cc -target wasm32-wasi -mexec-model=reactor -O2 -w -I "$H/web" -I "$B" -o "$B/buildings.wasm" "$H/web/crash_web.c" -Wl,--strip-all
# The car and the tipper: only when they are not there yet, for it needs numpy and fast-simplification.
[ -f "$B/vehicles.js" ] || { N=research/keel-twin; . $N/sources.sh; build/capstanc build -o "$B/shapes.c" $ROAD "$H/programs/vehicle_shapes.cap"; cc -O1 -w -I runtime -o "$B/shapes" "$B/shapes.c" -lm; for k in 0 11; do "$B/shapes" $k > "$B/v$k.txt"; done; python3 "$H/web/vehicles.py" "$B/vehicles.js" "2200:650:$B/v0.txt" "4000:1400:$B/v11.txt"; }
cp "$B/vehicles.js" "$H/build/page/"
for f in index.html laid.js draw.js craft.js post.js play.js worker.js; do [ -f "$H/web/$f" ] && cp "$H/web/$f" "$H/build/page/"; done; cp "$B/buildings.wasm" "$H/build/page/"
