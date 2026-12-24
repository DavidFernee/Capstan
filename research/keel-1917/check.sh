#!/bin/sh
# Builds and runs the checks with the native Capstan compiler. After `make native`, from anywhere; a few seconds.
set -eu
cd "$(dirname "$0")/../.."; D=research/keel-1917; N=research/keel-physics; mkdir -p "$D/build"; . "$N/sources.sh"
build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$D/build/flight_checks" $TESTS "$D/lib/flight.cap" "$D/lib/outline.cap" "$D/lib/rules.cap" "$D/programs/flight_checks.cap"; chmod 700 "$D/build/flight_checks"
bad=0; "$D/build/flight_checks" || bad=1
bytes() { CAPSTAN_GC_STATS=1 "$D/build/flight_checks" "$1" 2>&1 | sed -n 's/.*total_allocated=\([0-9]*\).*/\1/p'; }
short=$(bytes short); long=$(bytes long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: 20 shots and 400: the same $short bytes allocated"; else echo "FAIL: 20 shots allocate '$short' bytes and 400 '$long'"; bad=1; fi
exit $bad
