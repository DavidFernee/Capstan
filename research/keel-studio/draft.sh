#!/bin/sh
# Builds one of the programs quickly, through C, for looking at while working.   research/keel-studio/draft.sh NAME      after `make native`
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-studio; mkdir -p "$N/build"; . "$N/sources.sh"
if [ "$1" = lesson ] || [ "$1" = led ]; then CLASS=$LESSON; fi
build/capstanc-native build --strict --release --root . -o "$N/build/$1.c" $CLASS "$N/programs/$1.cap"
gcc -O3 -march=native -fwrapv -fno-math-errno -fno-trapping-math -w -Iruntime -o "$N/build/$1" "$N/build/$1.c" -lm -lpthread
