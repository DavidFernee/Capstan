#!/bin/sh
# The dance for a browser: Capstan to C by capstanc, C to WebAssembly by Zig's compiler (pip install ziglang==0.13.0).
set -eu
cd "$(dirname "$0")/../../.."; N=research/keel-livedance; . "$N/sources.sh"; mkdir -p "$N/build/page"
T="$N/build/trim-live_web"; rm -rf "$T"; USED="$(python3 -I research/keel-swan/trim.py "$T" $LIVE "$N/programs/live_web.cap")"
build/capstanc-native build --strict --release --root "$T" -o "$N/build/live_web.gen.c" $USED
# Two of the rules' own steps leave millions of bytes behind each time; live_web.c calls them through a function of its own that takes those back.
sed -i -E '/;$/!s/^(static .*) cv_fn_(nearest_doable|is_a_body_)\(/\1 as_made_\2(/' "$N/build/live_web.gen.c"
python3 -m ziglang cc -target wasm32-wasi -mexec-model=reactor -O2 -w -I "$N/web" -I "$N/build" -o "$N/build/page/dance.wasm" "$N/web/live_web.c" -Wl,--strip-all
build/capstanc-native build --strict --release --root . -o "$N/build/score_web.gen.c" $STAVE "$N/programs/score_web.cap"
python3 -m ziglang cc -target wasm32-wasi -mexec-model=reactor -O2 -w -I "$N/web" -I "$N/build" -o "$N/build/page/score.wasm" "$N/web/score_web.c" -Wl,--strip-all
