#!/bin/sh
# Builds Keel basketball with the native Capstan compiler and runs what can be measured, side by side.
#   research/keel-athletes/basketball/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../../.."; N=research/keel-athletes/basketball; mkdir -p "$N/build"
. "$N/sources.sh"
. research/keel/making.sh
make_() { out=$1; shift; made "$N/build/$out" "$@" "$N/programs/$out.cap"; }              # one past the size limit is built without what it never uses
(make_ hoop_checks $HOOPS; make_ laws_checks $REFEREE; make_ squad_checks $HOOPERS; make_ match_checks $GAME; make_ match_told $GAME; make_ match_sums $GAME) & one=$!
(make_ move_checks $MOVES; make_ strip $SKETCHED; make_ play_checks $SETTLED; make_ play_strip $SETTLED; make_ drill_checks $DRILLED; make_ drill_strip $DRILLED; make_ drill_acting $TRAINED; make_ possible_plays $PLAYED_OUT; make_ match_strip $PLAYED_SEEN; make_ match_acting $PLAYED_TOLD) & two=$!
(make_ arena_checks $ARENA; make_ arena_photo $ARENA; make_ acting $ACTING; make_ figure $CAST; make_ player_photo $CAST) & three=$!
wait $one; wait $two; wait $three
run_() { name=$1; shift; if "$N/build/$@" >"$N/build/$name.txt" 2>&1; then echo 0; else echo 1; fi >"$N/build/$name.ended"; }
run_ things hoop_checks things & run_ shots hoop_checks shots & run_ laws laws_checks & run_ arenas arena_checks & wait
run_ squad squad_checks & run_ moves move_checks & run_ play play_checks & wait
for s in 11 12 13; do run_ "match$s" match_checks "$s" & done; wait
for r in "0 2" "3 4" "5 5" "6 7" "8 8" "9 10" "11 12"; do set -- $r; run_ "drills$1" drill_checks "$1" "$2" & done; wait
run_ played_a possible_plays 7 14 20 4 & run_ played_b possible_plays 9 12 20 6 & run_ played_c possible_plays 9 6 20 9 & run_ played_d possible_plays 7 2 20 12 & wait     # a play each, and how many things it may still do that nobody could
bad=0
for p in things shots laws arenas squad moves play drills0 drills3 drills5 drills6 drills8 drills9 drills11 match11 match12 match13 played_a played_b played_c played_d; do cat "$N/build/$p.txt"; [ "$(cat "$N/build/$p.ended")" = 0 ] || bad=1; done
exit $bad
