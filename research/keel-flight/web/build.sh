#!/bin/sh
# The flight game's rules for a browser: Capstan to C by capstanc, C to WebAssembly by Zig's compiler (pip install ziglang==0.13.0).
set -eu
cd "$(dirname "$0")/../../.."; . research/keel-flight/sources.sh; mkdir -p $F/build
./build/capstanc build -o $F/build/flight.c $SORTIE $F/web/flight_web.cap
python3 -m ziglang cc -target wasm32-wasi -mexec-model=reactor -O2 -w -I $F/web -I $F/build -o $F/build/flight.wasm $F/web/flight_web.c -Wl,--strip-all
./build/capstanc build -o $F/build/crash.c $CRASH $F/web/crash_web.cap
python3 -m ziglang cc -target wasm32-wasi -mexec-model=reactor -O2 -w -I $F/web -I $F/build -o $F/build/crash.wasm $F/web/crash_web.c -Wl,--strip-all
./build/capstanc build -o $F/build/heard.c $HEARD $F/web/heard_web.cap
python3 -m ziglang cc -target wasm32-wasi -mexec-model=reactor -O2 -w -I $F/web -I $F/build -o $F/build/heard.wasm $F/web/heard_web.c -Wl,--strip-all
sh examples/shroud/menus/build.sh panel; M=examples/shroud/menus/web
mkdir -p $F/build/page; cp build/menu-panel.wasm build/menu-sounds.wasm $M/sound.js $M/menus.js $M/front.js $F/build/page/
cp research/keel-live/light.js $F/web/index.html $F/web/land.js $F/web/draw.js $F/web/play.js $F/web/crash.js $F/web/hear.js $F/build/flight.wasm $F/build/crash.wasm $F/build/heard.wasm $F/build/page/
sh examples/shroud/huds/build.sh solo; cp build/hud-solo.js $F/build/page/hud.js; cp $F/web/display.js $F/build/page/
