#!/bin/sh
# Nothing goes through anything: balls, bats, people, a crush of them, the ground. A longer run takes no more memory. About ten seconds.
#   research/keel-physics/check_apart.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-physics; mkdir -p "$N/build"
. "$N/sources.sh"
build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/apart_checks" $TESTS "$N/lib/apart.cap" "$N/programs/apart_checks.cap"; chmod 700 "$N/build/apart_checks"
bad=0; "$N/build/apart_checks" || bad=1
bytes() { CAPSTAN_GC_STATS=1 "$N/build/apart_checks" "$1" 2>&1 | sed -n 's/.*total_allocated=\([0-9]*\).*/\1/p'; }
short=$(bytes short); long=$(bytes long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: six people in a crowd, 20 frames and 400: the same $short bytes allocated"
else echo "FAIL: six people in a crowd, 20 frames allocate '$short' bytes and 400 '$long'"; bad=1; fi
exit $bad
