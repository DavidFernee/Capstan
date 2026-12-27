#!/bin/sh
# Builds Keel's physics engine with the native Capstan compiler (no C compiler, no other language) and runs its checks.
# This script only starts Capstan programs: run() does not yet start anything, so Capstan cannot do that part itself.
#   research/keel-physics/check.sh          after `make native`, from anywhere; about half an hour
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-physics; mkdir -p "$N/build"
. "$N/sources.sh"
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
make_ checks $TESTS "$N/programs/checks.cap"; make_ memory $TESTS "$N/programs/memory.cap"; make_ past_the_edge $TESTS "$N/programs/past_the_edge.cap"; make_ contact_checks $TESTS "$N/programs/contact_checks.cap"; make_ pace $TESTS "$N/programs/pace.cap"; make_ timber_checks $TESTS $SHIP "$N/programs/timber_checks.cap"; make_ sprung_checks $TESTS $SHIP "$N/programs/sprung_checks.cap"; make_ joint_checks $TESTS "$N/programs/joint_checks.cap"; (drawing; make_ drawn_checks $DRAWING_ONLY $DEMOS "$N/programs/tester.cap" $ROLLING "$N/programs/drawn_checks.cap"; make_ abrams_checks $DRAWING_ONLY $DEMOS "$N/programs/tester.cap" $ROLLING $ARMY "$N/programs/abrams_checks.cap"); make_ vehicle_checks $TESTS "$N/programs/rigs.cap" "$N/programs/vehicle_checks.cap"
make_ water_checks $TESTS $WATER "$N/programs/water_checks.cap"; make_ sea_checks $RIGGED $AT_SEA $PIXELS_ "$N/programs/tester.cap" "$N/programs/sea_checks.cap"
make_ holed_checks $RIGGED $AT_SEA $HOLED $PIXELS_ "$N/programs/tester.cap" "$N/programs/holed_checks.cap"
make_ tether_checks $TESTS $WATER $MOORED "$N/programs/tether_checks.cap"
make_ clear_checks $TESTS "$N/lib/crew.cap" "$N/programs/clear_checks.cap"; make_ spread_checks $TESTS "$N/lib/spread.cap" "$N/programs/spread_checks.cap"
bad=0
"$N/build/checks" || bad=1
make_ footing_checks $FOOTING "$N/programs/footing_checks.cap"; "$N/build/footing_checks" || bad=1
"$N/build/contact_checks" || bad=1
"$N/build/clear_checks" || bad=1
"$N/build/spread_checks" || bad=1
"$N/build/sprung_checks" || bad=1
"$N/build/joint_checks" || bad=1
"$N/build/vehicle_checks" || bad=1
"$N/build/drawn_checks" || bad=1
"$N/build/abrams_checks" || bad=1
"$N/build/timber_checks" || bad=1
"$N/build/water_checks" || bad=1
"$N/build/sea_checks" || bad=1
"$N/build/holed_checks" || bad=1
"$N/build/tether_checks" || bad=1
make_ splash_checks "$N/lib/number.cap" "$N/lib/splash.cap" "$N/programs/splash_checks.cap"; "$N/build/splash_checks" || bad=1
# Memory: a hundred times as many steps must allocate not one byte more.
bytes() { CAPSTAN_GC_STATS=1 "$N/build/$1" "$2" 2>&1 | sed -n 's/.*total_allocated=\([0-9]*\).*/\1/p'; }
short=$(bytes memory short); long=$(bytes memory long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: 200 steps and 20,000 steps allocate the same $short bytes: the step allocates nothing"
else echo "FAIL: 200 steps allocate '$short' bytes and 20,000 '$long'"; bad=1; fi
short=$(bytes clear_checks short); long=$(bytes clear_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: things stirred by hand in a box, 100 steps and 1,500: the same $short bytes allocated"
else echo "FAIL: things stirred by hand, 100 steps allocate '$short' bytes and 1,500 '$long'"; bad=1; fi
short=$(bytes spread_checks short); long=$(bytes spread_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a sail kept clear of its rigging, 5 frames and 40: the same $short bytes allocated"
else echo "FAIL: a sail kept clear of its rigging, 5 frames allocate '$short' bytes and 40 '$long'"; bad=1; fi
short=$(bytes timber_checks short); long=$(bytes timber_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a ship along a pile, 4,000 steps and 12,000: the same $short bytes allocated"
else echo "FAIL: a ship along a pile, 4,000 steps allocate '$short' bytes and 12,000 '$long'"; bad=1; fi
short=$(bytes joint_checks short); long=$(bytes joint_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a chain of every kind of joint, 200 steps and 5,000: the same $short bytes allocated"
else echo "FAIL: a chain of every kind of joint, 200 steps allocate '$short' bytes and 5,000 '$long'"; bad=1; fi
short=$(bytes vehicle_checks short); long=$(bytes vehicle_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a truck over rough country, 500 steps and 5,000: the same $short bytes allocated"
else echo "FAIL: a truck over rough country, 500 steps allocate '$short' bytes and 5,000 '$long'"; bad=1; fi
for what in water sea holed tether; do short=$(bytes ${what}_checks short); long=$(bytes ${what}_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: afloat in waves ($what), many more steps: the same $short bytes allocated"
else echo "FAIL: afloat in waves ($what), few steps allocate '$short' bytes and many more '$long'"; bad=1; fi; done
short=$(bytes timber_checks struck); long=$(bytes timber_checks stove)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a ship on a rock, before she strikes and after her planks and nails give way: the same $short bytes allocated"
else echo "FAIL: a ship on a rock allocates '$short' bytes in 1,000 steps and '$long' in 12,000"; bad=1; fi
if said=$("$N/build/past_the_edge" 2>&1); then echo "FAIL: 3,000 m/s was accepted"; bad=1
elif printf '%s' "$said" | grep -q 'CWE-190 prevented'; then echo "PASS: past the range of its numbers the engine stops with an overflow report and does not wrap"
else echo "FAIL: stopped for another reason: $said"; bad=1; fi
"$N/build/pace"
exit $bad
