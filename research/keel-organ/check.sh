#!/bin/sh
# Builds the organs, checks them against what is known of real ones, and voices every third key of every stop, or with "all" every key.      check.sh [all]
# About a minute on four cores, or two for all.
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-organ; . "$N/sources.sh"; mkdir -p "$N/build"; rm -f "$N/build/checks" "$N/build/voice" "$N/build/play"
each=3; if [ "${1:-}" = all ]; then each=1; fi
build_(){ out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
jobs=""; build_ checks $PLAYED "$N/programs/checks.cap" & jobs="$jobs $!"; build_ voice $ORGAN "$N/programs/voice.cap" & jobs="$jobs $!"; build_ play $PLAYED "$N/programs/play.cap" & jobs="$jobs $!"
for job in $jobs; do wait "$job"; done                                     # a program that will not build stops here
"$N/build/checks"
bad=0
for organ in 0 1; do
  jobs=""; for part in 0 1 2 3; do "$N/build/voice" $organ $each $part 4 > "$N/build/voiced_$organ$part.txt" & jobs="$jobs $!"; done
  for job in $jobs; do wait "$job" || bad=1; done
  grep -h "false" "$N/build/voiced_$organ"?.txt || true
  echo "organ $organ: $(cat "$N/build/voiced_$organ"?.txt | grep -c true) pipes speak, in tune to a third of a thousandth"
done
[ "$bad" = 0 ] || { echo "something is wrong"; exit 1; }
