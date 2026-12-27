#!/bin/sh
# Builds Keel's bicycle and riders with the native Capstan compiler (no C compiler, no other language) and runs what can be measured.
#   research/keel-cycle/check.sh          after `make native`, from anywhere. About fifteen minutes on four cores.
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-cycle; mkdir -p "$N/build"
. "$N/sources.sh"; picture_sources
PEOPLE_=research/keel-athletes
native() { build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap "$@"; }
# A program with a whole person in it is past the compiler's limit on size, so what it never uses is left out first (keel-athletes' whittle.py).
make_() { out=$1; shift; case " $* " in *"/lib/person.cap "*) set -- $(python3 -I $PEOPLE_/whittle.py "$PEOPLE_/build/whittled/cycle_$out" "$@");; esac; native -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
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
for f in drill_0 drill_1 drill_2 drill_3 balance bends power touch_2 touch_3; do cat "$N/build/$f.txt"; done
exit $bad
