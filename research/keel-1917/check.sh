#!/bin/sh
# Builds and runs the checks with the native Capstan compiler. After `make native`, from anywhere; about fifteen minutes, most of it two riders.
set -eu
cd "$(dirname "$0")/../.."; D=research/keel-1917; N=research/keel-physics; mkdir -p "$D/build"; . "$N/sources.sh"
build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$D/build/flight_checks" $TESTS "$D/lib/flight.cap" "$D/lib/outline.cap" "$D/lib/rules.cap" "$D/programs/flight_checks.cap"; chmod 700 "$D/build/flight_checks"
build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$D/build/battle_checks" $TESTS "$D/lib/flight.cap" "$D/lib/outline.cap" "$D/lib/rules.cap" "$D/lib/battle.cap" "$D/programs/battle_checks.cap"; chmod 700 "$D/build/battle_checks"
( T=research/keel-tack; . "$T/sources.sh"; for p in backs fitting ground ride_checks; do build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$D/build/$p" $TACK "$D/lib/ride.cap" "$D/programs/$p.cap"; chmod 700 "$D/build/$p"; done )
( N=research/keel-cloth; . "$N/sources.sh"; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$D/build/gallopers" $DRAWING "$D/lib/seat.cap" "$D/programs/gallopers.cap"; chmod 700 "$D/build/gallopers"
  build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$D/build/arming" $DRAWING "$D/programs/arming.cap"; chmod 700 "$D/build/arming" )
( A=research/keel-arms; . "$A/sources.sh"; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$D/build/blade" $ARMS "$D/programs/blade.cap"; chmod 700 "$D/build/blade" )
# The riders are Keel's shared people (keel-athletes) in the clothes of keel-cloth, built through C, which is several times quicker for them.
( O=research/keel-cloth/onto; N=research/keel-athletes; . "$N/sources.sh"; files="$(without "matches outline easel likeness touch feeling tape plays scenes sports three anyone crowd gait oval")"
  for p in measured riders; do build/capstanc build --release -o "$D/build/$p.c" $files $O/athlete.cap $O/drawn.cap $O/people.cap $O/sizing.cap $O/netted.cap $O/worn_by.cap "$D/lib/troop.cap" "$D/onto/view.cap" "$D/onto/$p.cap"; gcc -O2 -std=gnu11 -w -Iruntime "$D/build/$p.c" -o "$D/build/$p" -lm; done )
build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$D/build/rider_checks" research/keel-k7/lib/materials/materials.cap research/keel-k7/lib/core/noise.cap research/keel-k7/lib/core/mesh.cap "$D/programs/rider_checks.cap"; chmod 700 "$D/build/rider_checks"
build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$D/build/muster" $TESTS "$D/lib/flight.cap" "$D/lib/outline.cap" "$D/lib/rules.cap" "$D/lib/battle.cap" "$D/programs/muster.cap"; chmod 700 "$D/build/muster"
K=research/keel-k7/lib; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$D/build/seat_checks" $K/materials/materials.cap $K/core/noise.cap $K/core/mesh.cap "$D/lib/seat.cap" "$D/programs/seat_checks.cap"; chmod 700 "$D/build/seat_checks"
bad=0; "$D/build/seat_checks" || bad=1; mkdir -p "$D/build/check"; ( cd "$D/build/check"; ../muster 900 90 120 34; ../ride_checks ) || bad=1
for w in 1 7; do ( cd "$D/build/check"; ../backs $w 9500; ../blade; ../measured $w; ../gallopers $w 6 1; ../riders $w 6 1; ../rider_checks ) || bad=1; done
"$D/build/flight_checks" || bad=1; "$D/build/battle_checks" || bad=1
bytes() { CAPSTAN_GC_STATS=1 "$D/build/$1" "$2" 2>&1 | sed -n 's/.*total_allocated=\([0-9]*\).*/\1/p'; }
short=$(bytes flight_checks short); long=$(bytes flight_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: 20 shots and 400: the same $short bytes allocated"; else echo "FAIL: 20 shots allocate '$short' bytes and 400 '$long'"; bad=1; fi
short=$(bytes seat_checks short); long=$(bytes seat_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a second in the saddle and 200: the same $short bytes allocated"; else echo "FAIL: a second in the saddle allocates '$short' bytes and 200 '$long'"; bad=1; fi
short=$(bytes battle_checks short); long=$(bytes battle_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a second of battle and 200: the same $short bytes allocated"; else echo "FAIL: a second of battle allocates '$short' bytes and 200 '$long'"; bad=1; fi
exit $bad
