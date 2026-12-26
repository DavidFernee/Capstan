#!/bin/sh
# Builds Keel netball with the native Capstan compiler (no C compiler, no other language) and runs what can be measured, side by side.
#   research/keel-athletes/netball/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../../.."; N=research/keel-athletes/netball; mkdir -p "$N/build"
. "$N/sources.sh"
make_() { out=$1; shift; rm -f "$N/build/$out"; "${CAPSTANC:-build/capstanc-native}" native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@" "$N/programs/$out.cap"; chmod 700 "$N/build/$out"; }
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
make_ whistle $WHISTLED
make_ acted $TAPED
make_ skin $CAST
make_ strip $SKETCH
make_ play_strip $PLAYED
make_ figure $CAST
make_ player_photo $CAST
make_ arena_photo $ARENA
make_ arena_film $ARENA
run_() { name=$1; shift; if "$N/build/$@" >"$N/build/$name.txt" 2>&1; then echo 0; else echo 1; fi >"$N/build/$name.ended"; }
run_ ball goal_checks ball & run_ ring goal_checks ring & run_ throws goal_checks throws & run_ laws laws_checks laws & wait
run_ squad squad_checks squad & run_ moves move_checks & run_ play play_checks & wait
for s in 11 12 13; do run_ "match$s" match_checks "$s" & done; wait
for s in 13 21; do run_ "acted$s" acted_checks "$s" 1500 0 & done; wait
bad=0
for p in ball ring throws laws squad moves play match11 match12 match13 acted13 acted21; do cat "$N/build/$p.txt"; [ "$(cat "$N/build/$p.ended")" = 0 ] || bad=1; done
exit $bad
