#!/bin/sh
# Builds one of the programs through C, for work on this machine.   research/keel-livedance/class/draft.sh NAME      after `make native`
set -eu
cd "$(dirname "$0")/../../.."; N=research/keel-livedance/class; . "$N/sources.sh"; B=research/keel-livedance/build; mkdir -p "$B"
T="$B/trim-$1"; rm -rf "$T"; USED="$(python3 -I research/keel-swan/trim.py "$T" $CLASS "$N/programs/$1.cap")"
build/capstanc-native build --strict --release --root "$T" -o "$B/$1.c" $USED
tools/capstan-cc -O2 -w -Iruntime -o "$B/$1" "$B/$1.c" -lm -lpthread
