#!/bin/sh
# Drives the game with no page, natively; then presses the same in WebAssembly and looks for the same game. Needs build.sh to have run, and node.
set -eu
cd "$(dirname "$0")/../.."; G=research/keel-outback; . $G/sources.sh
run() { name=$1; shift; ./build/capstanc build -o build/outback-$name.c $GAME "$@" $G/programs/${name}_checks.cap && cc -O2 -w -std=gnu11 -Iruntime build/outback-$name.c -o build/outback-$name -lm && python3 -I -S bin/capstan-launch build/outback-$name > build/outback-$name.txt; }
run track $G/programs/pilot.cap & a=$!; run edge $G/programs/pilot.cap & b=$!; run escape & c=$!; bad=0; wait $a || bad=1; wait $b || bad=1; wait $c || bad=1
grep -hv '^press \|^tape \|^end' build/outback-track.txt build/outback-edge.txt build/outback-escape.txt
node research/keel-live/replay.js build/outback.wasm build/outback-track.txt & a=$!
node research/keel-live/replay.js build/outback.wasm build/outback-escape.txt & b=$!; wait $a || bad=1; wait $b || bad=1
exit $bad
