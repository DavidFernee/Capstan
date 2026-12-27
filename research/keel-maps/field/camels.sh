#!/bin/sh
# Bakes the camels and packs them. Usage: camels.sh OUTPUT.json   Needs the compiler (make), a C compiler, and Python with numpy.
set -eu
OUT="$(realpath -m "$1")"; cd "$(dirname "$0")/../../.."; N=research/keel-twin; . "$N/sources.sh"; M=research/keel-maps/field; mkdir -p build
./build/capstanc build -o build/bake-camels.c $CAMELS $M/bake.cap $M/bake_camels.cap
${CC:-cc} -O2 -w -std=gnu11 -Iruntime build/bake-camels.c -o build/bake-camels -lm
python3 -I -S bin/capstan-launch build/bake-camels > build/camels.txt
python3 $M/pack.py "$OUT" build/camels.txt
