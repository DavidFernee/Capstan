#!/bin/sh
# Windward: one Capstan source, three builds, one trace. Then the browser page.
set -eu
cd "$(dirname "$0")"; mkdir -p build/web; R="$(cd ../.. && pwd)"; H=research/keel-k7; K=$H/capstan
S="$(python3 sources.py game)"
cd "$R"; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o $H/build/trace-native $S; chmod +x $H/build/trace-native
build/capstanc build --strict --release --root . -o $H/build/windward.c $S; cd $H
cc -O2 -std=gnu11 -w -I../../runtime build/windward.c -o build/trace-c
# As the page does, the browser's trace gives back what each tick of the voyage took: nothing that lasts may be lost by it.
mkdir -p build/trace; sed 's/^            cv_fn_voyage_tick(cv_u_v);/            {size_t keep=cap_used;cv_fn_voyage_tick(cv_u_v);cap_used=keep;}/' build/windward.c > build/trace/windward.c; test "$(grep -c 'size_t keep=cap_used;cv_fn_voyage_tick' build/trace/windward.c)" = 1
emcc -O2 -w -DK7_TRACE -DK7_ARENA=402653184 -Iweb/shim -Ibuild/trace -o build/trace.js web/windward_web.c -s INITIAL_MEMORY=469762048 -s SINGLE_FILE=1 -s ENVIRONMENT=node 2>/dev/null
build/trace-native > build/trace-native.txt; build/trace-c > build/trace-c.txt; node --no-experimental-fetch build/trace.js > build/trace-wasm.txt
cmp build/trace-native.txt build/trace-c.txt; cmp build/trace-native.txt build/trace-wasm.txt
echo "PASS: the game and the voyage, $(wc -l < build/trace-native.txt) checkpoints identical in the native, C and WebAssembly builds ($(sha256sum < build/trace-native.txt | cut -c1-16))"
python3 tools/embed.py
emcc -O3 -w -Iweb/shim -Ibuild -o build/web/k7web.js web/k7_web.c web/windward_web.c host/k7_core.c host/k7_admit.c -s MIN_WEBGL_VERSION=2 -s MAX_WEBGL_VERSION=2 -s SINGLE_FILE=1 -s MODULARIZE=1 -s EXPORT_NAME=K7 -s INITIAL_MEMORY=67108864 -s ALLOW_MEMORY_GROWTH=1 -s ENVIRONMENT=web -s EXPORTED_FUNCTIONS=_malloc,_free,_main -s EXPORTED_RUNTIME_METHODS=GL,UTF8ToString
cp web/index.html web/windward.html web/gempier.html web/coast.json build/web/
for s in enterprize alma westgate bay standing mark dolphin albatross star0 star1 star2 port0 port1 port2 docks gem fleet cargo street port almarest hullrig set0 set6 part0 part1 part2 part3 part4 part5 part6 part7 part8 part9 part10 part11 part12 part13 part14 part15 set7 set8 set9 run6 tiller fender board strand eye fast boxship tug cup0 cup1 mini0 mini1 spray0 spray1 spray2 spray3 spray4 spray5 spray6 spray7 spray8 spray9 spray10 spray11 stones0 stones1 stones2 crew0 crew1 crew2 crew3 crew4 crew5 crew6 crew7 splash0 splash1 splash2 ladycutler guest0 guest1 guest2 guest3 guest4 guest5 guest6 guest7 guest8 guest9 guest10 guest11 guest12 guest13 skirt1 skirt2 skirt4 skirt6 skirt8 skirt10 skirt11 skirt12 skirt13 harness0 harness1 heaving coil fist eyesplice slackline slackheaving concertina reef0 reef1 reef2 lid slackfall hung allhung hanging fall laidby jacket0 jacket1 jacket2 jacket3 jacket4 jacket5 jacket6 jacket7 harness2 harness3; do python3 tools/shrink.py build/$s.k7 | gzip -9n | base64 -w 120 > build/web/$s.k7.txt; done
for s in bay docks gem fleet cargo street westgate almarest hullrig port fast boxship tug ladycutler set0 set6 set7 set8 set9 run6 stones0 stones1 stones2 crew0 crew1 crew2 crew3 crew4 crew5 crew6 crew7 jacket0 jacket1 jacket2 jacket3 jacket4 jacket5 jacket6 jacket7; do python3 tools/shrink.py build/light/$s.k7 | gzip -9n | base64 -w 120 > build/web/s_$s.k7.txt; done   # the light ones, for a telephone
for s in bay docks hullrig set0 crew0 crew1 crew2 crew3 crew4 crew5 crew6 crew7; do python3 tools/shrink.py build/first/$s.k7 | gzip -9n | base64 -w 120 > build/web/f_$s.k7.txt; done   # what a telephone begins with
python3 tools/phone.py
python3 tools/round_pictures.py   # her from all round, to look at and turn while the rest comes
