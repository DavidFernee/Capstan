#!/bin/sh
# Builds one of the programs quickly, through C, for looking at while working.   research/keel-swan/draft.sh NAME      after `make native`
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-swan; mkdir -p "$N/build"; . "$N/sources.sh"
t="$N/build/drafted/$1"; rm -rf "$t"; from=$(python3 -I "$N/trim.py" "$t" $(of_ "$1") "$N/programs/$1.cap")      # what it never uses is left out, as check.sh does
build/capstanc-native build --strict --release --root "$t" -o "$N/build/$1.c" $from
tools/capstan-cc -O2 -w -Iruntime -o "$N/build/$1" "$N/build/$1.c" -lm -lpthread
