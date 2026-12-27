#!/bin/sh
# Builds one of the programs quickly, through C, for looking at while working.   research/keel-studio/draft.sh NAME      after `make native`
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-studio; mkdir -p "$N/build"; . "$N/sources.sh"
if [ "$1" = lesson ] || [ "$1" = led ]; then CLASS=$LESSON; fi
# This one makes a shoe as well as reading people, so it goes without the veins of an arm, and all haircuts but a bun.
if [ "$1" = slippers ]; then CLASS=$(echo "$CLASS" | sed "s# [^ ]*/veins.cap# research/keel-athletes/lib/plain_arms.cap#; s# [^ ]*/keel-hair/lib/catalogue.cap# $N/lib/one_bun.cap#"); fi
if [ "$1" = say ]; then CLASS="$N/lib/voice.cap $N/lib/calls.cap"; fi
# What a program never uses is left out (keel-athletes' whittle.py), or it would be over the compiler's limit of 250,000 parts.
FEW=$(python3 -I research/keel-athletes/whittle.py "$N/build/whittled/$1" $CLASS "$N/programs/$1.cap")
build/capstanc-native build --strict --release --root . -o "$N/build/$1.c" $FEW
tools/capstan-cc -O3 -std=gnu11 -march=native -fwrapv -fno-math-errno -fno-trapping-math -w -Iruntime -o "$N/build/$1" "$N/build/$1.c" -lm -lpthread
