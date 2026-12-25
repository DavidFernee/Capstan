#!/bin/sh
# The war game for a browser: Capstan to C by capstanc, C to WebAssembly by Zig's compiler (pip install ziglang).
set -eu
cd "$(dirname "$0")/../.."; M=research/keel-maps; mkdir -p build/campaign
./build/capstanc build -o build/gameweb.c lib/shroud/*.cap lib/keel/coordinates.cap lib/keel/predicates.cap lib/keel/polygon.cap $M/ground.cap $M/forces.cap $M/chart.cap $M/game.cap $M/game_view.cap $M/actions.cap $M/beersheba_ground.cap $M/trooper.cap $M/condition.cap $M/herd.cap $M/camels.cap $M/wazza.cap $M/school_plan.cap $M/evening.cap $M/romani.cap $M/magdhaba.cap $M/rafa.cap $M/gaza.cap $M/second_gaza.cap $M/jerusalem.cap $M/jericho.cap $M/dial.cap $M/game_web.cap
python3 -m ziglang cc -target wasm32-wasi -mexec-model=reactor -O2 -w -I $M/web -I build -o build/game.wasm $M/web/game_web.c -Wl,--strip-all
(printf 'const RULES="'; base64 -w0 build/game.wasm; printf '";\n') > build/campaign/rules.js
cp $M/web/game.js $M/web/field.js build/campaign/
