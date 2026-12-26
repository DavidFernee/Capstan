#!/bin/sh
# Builds one of the programs quickly, through C, for looking at while working.   research/keel-swan/draft.sh NAME      after `make native`
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-swan; mkdir -p "$N/build"; . "$N/sources.sh"
build/capstanc-native build --strict --release --root . -o "$N/build/$1.c" $STAGE "$N/programs/$1.cap"
gcc -O2 -w -Iruntime -o "$N/build/$1" "$N/build/$1.c" -lm -lpthread
