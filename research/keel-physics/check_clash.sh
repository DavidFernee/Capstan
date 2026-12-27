#!/bin/sh
# Builds and runs the checks of cars that crumple, live: walls, posts, empty space, seventy side impacts, and twelve staged crashes of real cars.
#   research/keel-physics/check_clash.sh          after `make native`, from anywhere, in about a minute
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-physics; mkdir -p "$N/build"
. "$N/sources.sh"
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
make_ clash_checks $TESTS $CLASHES $SIDED "$N/programs/clash_checks.cap"; make_ staged_trials $TESTS $CLASHES "$N/programs/staged_trials.cap"; make_ side_trials $TESTS $CLASHES $SIDED "$N/programs/side_trials.cap"
bad=0
"$N/build/clash_checks" || bad=1
bytes() { CAPSTAN_GC_STATS=1 "$N/build/$1" "$2" 2>&1 | sed -n 's/.*total_allocated=\([0-9]*\).*/\1/p'; }
short=$(bytes clash_checks short); long=$(bytes clash_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: two cars crashing, 200 steps and 5,000: the same $short bytes allocated"
else echo "FAIL: two cars crashing, 200 steps allocate '$short' bytes and 5,000 '$long'"; bad=1; fi
exit $bad
