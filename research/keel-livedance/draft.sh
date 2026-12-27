#!/bin/sh
# Builds one of the programs through C, for work on this machine.   research/keel-livedance/draft.sh NAME      after `make native`
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-livedance; mkdir -p "$N/build"; . "$N/sources.sh"
# keel-swan's trim.py leaves out what a program never uses: whole, she and her stage are more than the compiler takes.
T="$N/build/trim-$1"; rm -rf "$T"; USED="$(python3 -I research/keel-swan/trim.py "$T" $LIVE "$N/programs/$1.cap")"
build/capstanc-native build --strict --release --root "$T" -o "$N/build/$1.c" $USED
tools/capstan-cc -O2 -w -Iruntime -o "$N/build/$1" "$N/build/$1.c" -lm -lpthread
