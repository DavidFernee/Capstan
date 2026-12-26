#!/bin/sh
# Keel fire for a browser: Capstan to C by capstanc, C to WebAssembly by Zig's compiler (pip install ziglang==0.13.0). Leaves the whole page in build/page.
#   research/keel-fire/web/build.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../../.."; . research/keel-fire/sources.sh; B=$H/build/web; mkdir -p "$B" "$H/build/page"
build/capstanc build -o "$B/fire.c" $REAL $FIRE "$H/lib/valley.cap" "$H/web/fire_web.cap"
python3 -m ziglang cc -target wasm32-wasi -mexec-model=reactor -O2 -w -I "$H/web" -I "$B" -o "$H/build/page/fire.wasm" "$H/web/fire_web.c" -Wl,--strip-all
for f in index.html fire.js worker.js; do [ -f "$H/web/$f" ] || continue; cp "$H/web/$f" "$H/build/page/"; done
