#!/bin/sh
# Builds and runs the crash comparisons, and the checks of ships built from the materials library, of the sound of struck things and trodden ground and of forces read off at touches. Apart from check.sh so that it can be run alone, in under half a minute.
#   research/keel-physics/check_crash.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-physics; M=research/keel-materials/lib; mkdir -p "$N/build"
. "$N/sources.sh"
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
CRASH="$N/lib/crumple.cap $N/lib/collide.cap"
make_ crash_trials $TESTS $CRASH "$N/programs/crash_trials.cap"
make_ hewn_checks $TESTS $SHIP "$M/record.cap" "$M/origins.cap" "$M/stuffs.cap" "$M/timbers.cap" "$M/makings.cap" "$M/crosswise.cap" "$N/lib/hewn.cap" "$N/programs/hewn_checks.cap"
make_ struck_checks $TESTS "$M/record.cap" "$M/origins.cap" "$M/stuffs.cap" "$M/timbers.cap" "$M/makings.cap" "$M/load.cap" "$M/crosswise.cap" "$N/lib/struck.cap" "$N/programs/struck_checks.cap"
make_ trodden_checks $TESTS "$M/ground.cap" "$N/lib/trodden.cap" "$N/programs/trodden_checks.cap"
make_ propeller_checks $TESTS "$N/lib/propeller.cap" "$N/programs/propeller_checks.cap"
make_ sounds_checks $TESTS "$N/lib/footfall.cap" "$N/lib/room.cap" "$N/lib/thunder.cap" "$N/lib/wheels.cap" "$N/programs/sounds_checks.cap"
make_ felt_checks $TESTS "$N/lib/felt.cap" "$N/programs/felt_checks.cap"
bad=0
"$N/build/crash_trials" || bad=1
"$N/build/hewn_checks" || bad=1
"$N/build/struck_checks" || bad=1
"$N/build/trodden_checks" || bad=1
"$N/build/propeller_checks" || bad=1
"$N/build/sounds_checks" || bad=1
"$N/build/felt_checks" || bad=1
bytes() { CAPSTAN_GC_STATS=1 "$N/build/$1" "$2" 2>&1 | sed -n 's/.*total_allocated=\([0-9]*\).*/\1/p'; }
short=$(bytes crash_trials short); long=$(bytes crash_trials long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a train into a car, 200 steps and 6,000: the same $short bytes allocated"
else echo "FAIL: a train into a car, 200 steps allocate '$short' bytes and 6,000 '$long'"; bad=1; fi
short=$(bytes felt_checks short); long=$(bytes felt_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: forces read 200 times and 20,000: the same $short bytes allocated"
else echo "FAIL: forces read 200 times allocate '$short' bytes and 20,000 '$long'"; bad=1; fi
exit $bad
