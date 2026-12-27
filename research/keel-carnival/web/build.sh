#!/bin/sh
# The rides' rules for a browser: Capstan to C by capstanc, C to WebAssembly by Zig's compiler (pip install ziglang==0.13.0); and the page's own files beside them.
set -eu
cd "$(dirname "$0")/../../.."; . research/keel-carnival/sources.sh; mkdir -p $R/build/page
./build/capstanc build -o $R/build/carnival.c $RIDES $R/web/carnival_web.cap
python3 -m ziglang cc -target wasm32-wasi -mexec-model=reactor -O2 -w -I $R/web -I $R/build -o $R/build/page/carnival.wasm $R/web/carnival_web.c -Wl,--strip-all
cp research/keel-live/light.js research/keel-people/web/figures.js research/keel-people/web/life.js research/keel-people/web/crowd.js $R/web/*.js $R/web/index.html $R/build/page/
