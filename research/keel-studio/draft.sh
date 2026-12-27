#!/bin/sh
# Builds one of the programs quickly, through C, for looking at while working.   research/keel-studio/draft.sh NAME      after `make native`
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-studio; mkdir -p "$N/build"; . "$N/sources.sh"
if [ "$1" = lesson ] || [ "$1" = led ]; then CLASS=$LESSON; fi
if [ "$1" = say ]; then CLASS="$N/lib/voice.cap $N/lib/calls.cap"; fi
# What a program never uses is left out (keel-swan's trim.py), or it would be over the compiler's limit of 250,000 parts.
T_="$N/build/parts/$1"; mkdir -p "$T_/lib/native"; FEW=$(python3 -I research/keel-swan/trim.py "$T_" $CLASS "$N/programs/$1.cap"); cp lib/native/rt.cap "$T_/lib/native/"
( cd "$T_"; "$OLDPWD/build/capstanc-native" build --strict --release --root . -o "$OLDPWD/$N/build/$1.c" $FEW )
gcc -O3 -march=native -fwrapv -fno-math-errno -fno-trapping-math -w -Iruntime -o "$N/build/$1" "$N/build/$1.c" -lm -lpthread
