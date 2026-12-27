#!/bin/bash
# Builds Keel's bicycle and riders with the Capstan compiler and runs what can be measured.
#   research/keel-cycle/check.sh          after `make native`, from anywhere. About half an hour on four cores.
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-cycle; mkdir -p "$N/build"
. "$N/sources.sh"; picture_sources
. research/keel/making.sh; M=research/keel-modern; ( N=research/keel-athletes; . $M/sources.sh )          # that writes the paints that know the clothes
# Whoever measures a whole person, or draws one, is past the compiler's limit on size: making.sh leaves out what a program never uses, and sends it through C if it is too large even so.
make_() { out=$1; shift; made "$N/build/$out" "$@"; }
T="$N/programs/tester.cap"; bad=0
make_ drive_checks $CYCLE $T "$N/programs/drive_checks.cap" & a=$!
make_ ride_checks $CYCLE $T "$N/programs/ride_checks.cap" & b=$!
make_ line_checks $LINE $T "$N/programs/line_checks.cap" & e=$!
( undrawn_sources; make_ able_checks $DRAWN $ABLE $T "$N/programs/able_checks.cap" ) & c=$!
( undrawn_sources; make_ touch_checks $DRAWN $T "$N/programs/touch_checks.cap" ) & d=$!
wait $a; wait $b; wait $c; wait $d; wait $e
make_ ride $CYCLE "$N/programs/ride.cap" & a=$!
make_ still $DRAWN "$N/programs/still.cap" & b=$!
make_ ridden $DRAWN "$N/programs/ridden.cap" & c=$!
make_ film $DRAWN "$N/programs/film.cap" & d=$!
wait $a; wait $b; wait $c; wait $d
make_ drilled $DRAWN $PRACTICE "$N/programs/drilled.cap" & a=$!
bones_sources
make_ drill_checks $BONES $T "$N/programs/drill_checks.cap" & b=$!
wait $a; wait $b
writer_sources
make_ write_rider $DRAWN $WRITTEN "$N/programs/write_rider.cap" & a=$!
make_ write_bicycle $DRAWN $WRITTEN "$N/programs/write_bicycle.cap" & b=$!
wait $a; wait $b
"$N/build/drive_checks" || bad=1
"$N/build/able_checks" || bad=1
"$N/build/line_checks" || bad=1
for w in 0 1 2 3; do "$N/build/drill_checks" $w > "$N/build/drill_$w.txt" & eval "p$w=\$!"; done
wait $p0 || bad=1; wait $p1 || bad=1; wait $p2 || bad=1; wait $p3 || bad=1
"$N/build/ride_checks" balance > "$N/build/balance.txt" & a=$!
"$N/build/ride_checks" bends > "$N/build/bends.txt" & b=$!
"$N/build/ride_checks" power > "$N/build/power.txt" & c=$!
wait $a || bad=1; wait $b || bad=1; wait $c || bad=1
"$N/build/touch_checks" 2 > "$N/build/touch_2.txt" & a=$!
"$N/build/touch_checks" 3 > "$N/build/touch_3.txt" & b=$!
wait $a || bad=1; wait $b || bad=1
"$N/build/touch_checks" 5 > "$N/build/touch_5.txt" || bad=1
for f in drill_0 drill_1 drill_2 drill_3 balance bends power touch_2 touch_3 touch_5; do cat "$N/build/$f.txt"; done
exit $bad
