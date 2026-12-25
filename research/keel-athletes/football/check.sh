#!/bin/sh
# Builds Keel Football with the native Capstan compiler (no C compiler, no other language) and runs what can be measured. About two minutes.
#   research/keel-athletes/football/check.sh          after `make native`, from anywhere
#   research/keel-athletes/football/check.sh keep     works out the takes afresh instead of comparing them
set -eu
cd "$(dirname "$0")/../../.."; N=research/keel-athletes/football; mkdir -p "$N/build" "$N/takes"
. "$N/sources.sh"
make_() { out=$1; shift; "${CAPSTANC:-build/capstanc-native}" native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
make_ checks $MOVES "$N/programs/checks.cap"
make_ strip $MOVES "$N/programs/strip.cap"
make_ bouts $BOUTS "$N/programs/bouts.cap"
make_ pair $BOUTS "$N/programs/pair.cap"
make_ keep $BOUTS "$N/programs/keep.cap"
make_ film $FILM "$N/programs/film.cap"
"$N/build/bouts"
i=0
for t in $TAKES; do
    "$N/build/keep" $i >"$N/build/$t.csv"
    if [ "${1:-}" = keep ]; then cp "$N/build/$t.csv" "$N/takes/$t.csv"; fi
    cmp "$N/build/$t.csv" "$N/takes/$t.csv" || { echo "$t.csv is not what the physics gives now: run check.sh keep and look at it"; exit 1; }
    i=$((i + 1))
done
"$N/build/checks"
