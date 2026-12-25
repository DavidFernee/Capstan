#!/bin/sh
# Drives the game with no page, natively; then presses the same in WebAssembly and looks for the same game. Needs build.sh to have run, and node.
set -eu
cd "$(dirname "$0")/../.."; G=research/keel-outback; . $G/sources.sh
run() { ./build/capstanc build -o build/outback-$1.c $GAME $G/programs/pilot.cap $G/programs/$1_checks.cap && cc -O2 -w -std=gnu11 -Iruntime build/outback-$1.c -o build/outback-$1 -lm && python3 -I -S bin/capstan-launch build/outback-$1 > build/outback-$1.txt; }
run track & a=$!; run edge & b=$!; bad=0; wait $a || bad=1; wait $b || bad=1
grep -hv '^press \|^tape \|^end' build/outback-track.txt build/outback-edge.txt
node research/keel-live/replay.js build/outback.wasm build/outback-track.txt || bad=1
exit $bad
