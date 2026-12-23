#!/bin/sh
# Windward: one Capstan source, three builds, one trace. Then the browser page.
set -eu
cd "$(dirname "$0")"; mkdir -p build/web; R="$(cd ../.. && pwd)"; H=research/keel-k7; K=$H/capstan
S="$K/mesh.cap $K/coast.cap $K/bay.cap $K/windward.cap $K/trace.cap"
cd "$R"; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o $H/build/trace-native $S; chmod +x $H/build/trace-native
build/capstanc build --strict --release --root . -o $H/build/windward.c $S; cd $H
cc -O2 -std=gnu11 -w -I../../runtime build/windward.c -o build/trace-c
emcc -O2 -w -DK7_TRACE -Iweb/shim -Ibuild -o build/trace.js web/windward_web.c -s INITIAL_MEMORY=33554432 -s SINGLE_FILE=1 -s ENVIRONMENT=node 2>/dev/null
build/trace-native > build/trace-native.txt; build/trace-c > build/trace-c.txt; node --no-experimental-fetch build/trace.js > build/trace-wasm.txt
cmp build/trace-native.txt build/trace-c.txt; cmp build/trace-native.txt build/trace-wasm.txt
echo "PASS: Windward, $(wc -l < build/trace-native.txt) checkpoints over 30,000 ticks identical in the native, C and WebAssembly builds ($(sha256sum < build/trace-native.txt | cut -c1-16))"
python3 tools/embed.py
emcc -O3 -w -Iweb/shim -Ibuild -o build/web/k7web.js web/k7_web.c web/windward_web.c host/k7_core.c host/k7_admit.c -s MIN_WEBGL_VERSION=2 -s MAX_WEBGL_VERSION=2 -s SINGLE_FILE=1 -s MODULARIZE=1 -s EXPORT_NAME=K7 -s INITIAL_MEMORY=67108864 -s ALLOW_MEMORY_GROWTH=1 -s ENVIRONMENT=web -s EXPORTED_FUNCTIONS=_malloc,_free,_main -s EXPORTED_RUNTIME_METHODS=GL,UTF8ToString
cp web/index.html web/windward.html web/coast.json build/web/
for s in enterprize alma westgate bay standing mark dolphin albatross star0 star1 star2 port0 port1 port2; do gzip -9nc build/$s.k7 | base64 -w 120 > build/web/$s.k7.txt; done
