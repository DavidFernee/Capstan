#!/bin/sh
# The Big Wet for a browser: build/outback.html, one file with nothing to fetch, and build/outback, the same with a small page first and the rest beside it. Capstan to C by capstanc (make native), C to WebAssembly by Zig's
# compiler (pip install ziglang). The Bushmaster's outside is drawn once, by a native program, from research/keel-twin.
set -eu
cd "$(dirname "$0")/../.."; G=research/keel-outback; L=research/keel-live; mkdir -p build
( N=research/keel-twin; . $N/sources.sh; . $G/sources.sh
  ./build/capstanc build -o build/outback-bake.c $VEHICLES $BODIES $G/truck.cap $G/cast.cap $G/props.cap $L/bake.cap $G/programs/bake.cap
  cc -O2 -w -std=gnu11 -Iruntime build/outback-bake.c -o build/outback-bake -lm
  python3 -I -S bin/capstan-launch build/outback-bake > build/outback-models.txt ) & baking=$!
./build/capstanc build -o build/outback-sounds.c research/keel-twin/lib/science/real.cap research/keel-physics/lib/footfall.cap research/keel-physics/lib/thunder.cap research/keel-physics/lib/room.cap $G/sounds.cap $G/programs/sounds.cap
cc -O2 -w -std=gnu11 -Iruntime build/outback-sounds.c -o build/outback-sounds -lm
python3 -I -S bin/capstan-launch build/outback-sounds > build/outback-sounds.txt
. $G/sources.sh
./build/capstanc build -o build/outback.c $GAME $G/page.cap
python3 -m ziglang cc -target wasm32-wasi -mexec-model=reactor -O2 -w -I $L -I build -DGAME='"outback.c"' -o build/outback.wasm $L/live.c -Wl,--strip-all
# The nine people take two or three minutes and up to about five gigabytes each, so two are made at a time, and each is kept until something they are made from changes.
./build/capstanc build -o build/outback-people.c $MAKERS
now=$(cksum < build/outback-people.c)
cc -O2 -w -std=gnu11 -Iruntime build/outback-people.c -o build/outback-people -lm
one() { [ "$(cat "build/outback-people-$1.sum" 2>/dev/null)" = "$now" ] && return; python3 -I -S bin/capstan-launch build/outback-people "$1" 2200 > "build/outback-people-$1.new"; mv "build/outback-people-$1.new" "build/outback-people-$1.txt"; echo "$now" > "build/outback-people-$1.sum"; }
for two in "0 1" "2 3" "4 5" "6 7" "8"; do jobs_=; for i in $two; do one "$i" & jobs_="$jobs_ $!"; done; for j in $jobs_; do wait "$j"; done; done
wait $baking
cat build/outback-people-?.txt >> build/outback-models.txt
sh examples/shroud/huds/build.sh wet
for m in cell map; do sh examples/shroud/menus/build.sh $m; done
printf '{%s}' "$(tr -d '\n' < build/outback-sounds.txt | sed 's/,$//')" > build/outback-sounds.json
python3 -I $L/page.py $G/page.html $L/live.js build/outback-models.txt build/outback.wasm build/outback.html beside=build/outback \
  NOISE=$G/noise.js HUD=build/hud-wet.js DISPLAY=$G/display.js sounds.json:build/outback-sounds.json near.jpg:$G/land-near.jpg far.jpg:$G/land-far.jpg examples/shroud/menus/web build cell map
ls -l build/outback.html build/outback
