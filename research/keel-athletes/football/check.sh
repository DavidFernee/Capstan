#!/bin/sh
# Builds Keel Football with the native Capstan compiler (no C compiler, no other language) and runs what can be measured. About two minutes.
#   research/keel-athletes/football/check.sh          after `make native`, from anywhere
#   research/keel-athletes/football/check.sh keep     works out the takes afresh instead of comparing them
set -eu
cd "$(dirname "$0")/../../.."; N=research/keel-athletes/football; mkdir -p "$N/build" "$N/takes"
. "$N/sources.sh"
make_() { out=$1; shift; "${CAPSTANC:-build/capstanc-native}" native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
make_ checks $MOVES "$N/programs/checks.cap"
make_ drill $DRILL "$N/programs/drill.cap"
make_ strip $MOVES "$N/programs/strip.cap"
make_ bouts $BOUTS "$N/programs/bouts.cap"
make_ pair $BOUTS "$N/programs/pair.cap"
make_ keep $BOUTS "$N/programs/keep.cap"
# The film is past the compiler's limit on size, so it is built without what it never uses.
make_ film $(python3 -I research/keel-athletes/whittle.py "$N/build/whittled" $FILM "$N/programs/film.cap")
# The contests in eight parts at once: tackles of three kinds, rucks and bumps, the ball held in a tackle, marks, the ball got away in a tackle, more pairs of players.
all_=""; for k in 0 1 2 3 4 5 6 7; do "$N/build/bouts" $k >"$N/build/bouts_$k.txt" & all_="$all_ $!"; done
bad=0; for p in $all_; do wait "$p" || bad=1; done; cat "$N"/build/bouts_?.txt; [ $bad = 0 ]
i=0
for t in $TAKES; do
    "$N/build/keep" $i >"$N/build/$t.csv"
    if [ "${1:-}" = keep ]; then cp "$N/build/$t.csv" "$N/takes/$t.csv"; fi
    cmp "$N/build/$t.csv" "$N/takes/$t.csv" || { echo "$t.csv is not what the physics gives now: run check.sh keep and look at it"; exit 1; }
    i=$((i + 1))
done
"$N/build/checks"
( cd "$N/takes"; ../build/drill 99 )
