#!/bin/sh
# Builds one of the programs through C, for work on this machine.   research/keel-livedance/draft.sh NAME      after `make native`
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-livedance; mkdir -p "$N/build"; . "$N/sources.sh"
build/capstanc-native build --strict --release --root . -o "$N/build/$1.c" $LIVE "$N/programs/$1.cap"
gcc -O2 -w -Iruntime -o "$N/build/$1" "$N/build/$1.c" -lm -lpthread
