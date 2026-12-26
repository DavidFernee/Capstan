#!/bin/sh
# The dance for a browser: Capstan to C by capstanc, C to WebAssembly by Zig's compiler (pip install ziglang==0.13.0).
set -eu
cd "$(dirname "$0")/../../.."; N=research/keel-livedance; . "$N/sources.sh"; mkdir -p "$N/build/page"
build/capstanc-native build --strict --release --root . -o "$N/build/live_web.gen.c" $LIVE "$N/programs/live_web.cap"
python3 -m ziglang cc -target wasm32-wasi -mexec-model=reactor -O2 -w -I "$N/web" -I "$N/build" -o "$N/build/page/dance.wasm" "$N/web/live_web.c" -Wl,--strip-all
build/capstanc-native build --strict --release --root . -o "$N/build/score_web.gen.c" $STAVE "$N/programs/score_web.cap"
python3 -m ziglang cc -target wasm32-wasi -mexec-model=reactor -O2 -w -I "$N/web" -I "$N/build" -o "$N/build/page/score.wasm" "$N/web/score_web.c" -Wl,--strip-all
