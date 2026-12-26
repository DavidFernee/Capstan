#!/bin/sh
# Builds the organ, checks its pipes against what is known of real ones, and voices every pipe the Great and Pedal need. About a minute on four cores.
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-organ; . "$N/sources.sh"; mkdir -p "$N/build"
build_(){ out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
build_ checks $PLAYED "$N/programs/checks.cap" & build_ voice $ORGAN "$N/programs/voice.cap" & build_ play $PLAYED "$N/programs/play.cap" & wait
jobs=""; bad=0
all(){ "$N/build/voice" "$@" > "$N/build/voiced_$1_$2_$5.txt" || { grep false "$N/build/voiced_$1_$2_$5.txt"; return 1; }; }
"$N/build/checks" & jobs="$jobs $!"
all 0 24 108 1 0 & jobs="$jobs $!"
all 1 24 96 1 0 & jobs="$jobs $!"
all 2 24 93 1 0 & jobs="$jobs $!"
for job in $jobs; do wait "$job" || bad=1; done
jobs=""; all 0 48 108 1 2 & jobs="$jobs $!"; all 0 55 111 1 3 & jobs="$jobs $!"
all 0 24 54 1 -4 & jobs="$jobs $!"
for job in $jobs; do wait "$job" || bad=1; done
[ "$bad" = 0 ] && echo "every pipe speaks, in tune to a third of a thousandth" || { echo "something is wrong"; exit 1; }
