#!/bin/sh
# The violin, the clarinet and the hall for a browser: Capstan to C by capstanc, C to WebAssembly by Zig's compiler (pip install ziglang==0.13.0).
#   research/keel-physics/web/build.sh ; node research/keel-physics/web/time.mjs ROWS.txt
set -eu
cd "$(dirname "$0")/../../.."; N=research/keel-physics; . "$N/sources.sh"; mkdir -p "$N/build/web"
./build/capstanc build -o "$N/build/web/orchestra.c" $T/science/real.cap $LUNGS $ORCHESTRA "$N/web/orchestra_web.cap"
python3 -m ziglang cc -target wasm32-wasi -mexec-model=reactor -O2 -w -I "$N/web" -I "$N/build/web" -o "$N/build/web/orchestra.wasm" "$N/web/orchestra_web.c" -Wl,--strip-all
