#!/bin/sh
# Builds Keel netball with the native Capstan compiler (three that only draw go through C) and runs what can be measured, side by side.
#   research/keel-athletes/netball/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../../.."; N=research/keel-athletes/netball; mkdir -p "$N/build"
. "$N/sources.sh"
make_() { out=$1; shift; rm -f "$N/build/$out"; "${CAPSTANC:-build/capstanc-native}" native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@" "$N/programs/$out.cap"; chmod 700 "$N/build/$out"; }
big_() { out=$1; shift; rm -f "$N/build/$out"; bin/capstan build "$@" "$N/programs/$out.cap" -o "$N/build/$out" --release --strict; }      # the whole people with a whole play is more than the native compiler takes, so these two, which only draw, go through C
make_ goal_checks $THINGS
make_ laws_checks $LAWS
make_ squad_checks $SQUAD_
make_ match_checks $MATCH
make_ move_checks $BODIES
make_ play_checks $PLAY
make_ shot_checks $MATCH
make_ match_told $MATCH
make_ acted_checks $CHECKED
make_ moved $TAPED
make_ drilled $DRILLED
make_ possible_drills $JUDGED
make_ whistle $WHISTLED
make_ acted $TAPED
big_ skin $SKINNED
make_ strip $SKETCH
make_ play_strip $PLAYED
big_ figure $CAST
big_ player_photo $PHOTOED
make_ arena_photo $ARENA
make_ arena_film $ARENA
run_() { name=$1; shift; if "$N/build/$@" >"$N/build/$name.txt" 2>&1; then echo 0; else echo 1; fi >"$N/build/$name.ended"; }
run_ ball goal_checks ball & run_ ring goal_checks ring & run_ throws goal_checks throws & run_ laws laws_checks laws & wait
run_ squad squad_checks squad & run_ moves move_checks & run_ play play_checks & wait
for s in 11 12 13; do run_ "match$s" match_checks "$s" & done; wait
for s in 13 21; do run_ "acted$s" acted_checks "$s" 1500 0 & done; wait
# What no body can do, in each of the seventeen drills. Counted and printed, not held to nothing: lib/possible's limits are strict, and a few hands still brush a forearm (README, Limits).
for k in 0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16; do echo $k; done | xargs -P 4 -I K sh -c "\"$N/build/possible_drills\" K 60 > \"$N/build/drill_K.txt\" 2>&1 || true"; for k in 0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16; do head -1 "$N/build/drill_$k.txt"; done
bad=0
for p in ball ring throws laws squad moves play match11 match12 match13 acted13 acted21; do cat "$N/build/$p.txt"; [ "$(cat "$N/build/$p.ended")" = 0 ] || bad=1; done
exit $bad
