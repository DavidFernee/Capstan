#!/bin/sh
# Builds and runs the checks with the native Capstan compiler. After `make native`, from anywhere; about five minutes.
set -eu
cd "$(dirname "$0")/../.."; D=research/keel-1917; N=research/keel-physics; mkdir -p "$D/build"; . "$N/sources.sh"
build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$D/build/flight_checks" $TESTS "$D/lib/flight.cap" "$D/lib/outline.cap" "$D/lib/rules.cap" "$D/programs/flight_checks.cap"; chmod 700 "$D/build/flight_checks"
build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$D/build/battle_checks" $TESTS "$D/lib/flight.cap" "$D/lib/outline.cap" "$D/lib/rules.cap" "$D/lib/battle.cap" "$D/programs/battle_checks.cap"; chmod 700 "$D/build/battle_checks"
( T=research/keel-tack; . "$T/sources.sh"; for p in backs fitting ground ride_checks; do build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$D/build/$p" $TACK "$D/lib/ride.cap" "$D/programs/$p.cap"; chmod 700 "$D/build/$p"; done )
( N=research/keel-cloth; . "$N/sources.sh"; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$D/build/gallopers" $DRAWING "$D/lib/seat.cap" "$D/programs/gallopers.cap"; chmod 700 "$D/build/gallopers" )
( A=research/keel-arms; . "$A/sources.sh"; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$D/build/blade" $ARMS "$D/programs/blade.cap"; chmod 700 "$D/build/blade" )
F=research/keel-face/lib; M=research/keel-medical/lib; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$D/build/heads" $M/core/fixed.cap $M/tissue/optics.cap $M/tissue/kinds.cap $M/form/solid.cap $M/human/adult.cap $F/clay.cap $F/tress.cap $F/bricks.cap $F/looks.cap $F/lips.cap $F/muscle.cap $F/face.cap $F/mouth.cap $F/view.cap $F/skin.cap $F/locks.cap $F/hairs.cap "$D/programs/heads.cap"; chmod 700 "$D/build/heads"
build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$D/build/head_checks" research/keel-k7/lib/materials/materials.cap research/keel-k7/lib/core/noise.cap research/keel-k7/lib/core/mesh.cap "$D/programs/head_checks.cap"; chmod 700 "$D/build/head_checks"
build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$D/build/muster" $TESTS "$D/lib/flight.cap" "$D/lib/outline.cap" "$D/lib/rules.cap" "$D/lib/battle.cap" "$D/programs/muster.cap"; chmod 700 "$D/build/muster"
K=research/keel-k7/lib; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$D/build/seat_checks" $K/materials/materials.cap $K/core/noise.cap $K/core/mesh.cap "$D/lib/seat.cap" "$D/programs/seat_checks.cap"; chmod 700 "$D/build/seat_checks"
bad=0; "$D/build/seat_checks" || bad=1; mkdir -p "$D/build/check"; ( cd "$D/build/check"; ../muster 900 90 120 34; ../ride_checks ) || bad=1
for w in 1 7; do ( cd "$D/build/check"; ../heads $w; ../head_checks ) || bad=1; done
"$D/build/flight_checks" || bad=1; "$D/build/battle_checks" || bad=1
bytes() { CAPSTAN_GC_STATS=1 "$D/build/$1" "$2" 2>&1 | sed -n 's/.*total_allocated=\([0-9]*\).*/\1/p'; }
short=$(bytes flight_checks short); long=$(bytes flight_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: 20 shots and 400: the same $short bytes allocated"; else echo "FAIL: 20 shots allocate '$short' bytes and 400 '$long'"; bad=1; fi
short=$(bytes seat_checks short); long=$(bytes seat_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a second in the saddle and 200: the same $short bytes allocated"; else echo "FAIL: a second in the saddle allocates '$short' bytes and 200 '$long'"; bad=1; fi
short=$(bytes battle_checks short); long=$(bytes battle_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a second of battle and 200: the same $short bytes allocated"; else echo "FAIL: a second of battle allocates '$short' bytes and 200 '$long'"; bad=1; fi
exit $bad
