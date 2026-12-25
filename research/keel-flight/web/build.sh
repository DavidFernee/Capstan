#!/bin/sh
# The flight game's rules for a browser: Capstan to C by capstanc, C to WebAssembly by Zig's compiler (pip install ziglang==0.13.0).
set -eu
cd "$(dirname "$0")/../../.."; . research/keel-flight/sources.sh; mkdir -p $F/build
./build/capstanc build -o $F/build/flight.c $SORTIE $F/web/flight_web.cap
python3 -m ziglang cc -target wasm32-wasi -mexec-model=reactor -O2 -w -I $F/web -I $F/build -o $F/build/flight.wasm $F/web/flight_web.c -Wl,--strip-all
mkdir -p $F/build/page; cp research/keel-live/light.js $F/web/index.html $F/web/land.js $F/web/draw.js $F/web/play.js $F/build/flight.wasm $F/build/page/
