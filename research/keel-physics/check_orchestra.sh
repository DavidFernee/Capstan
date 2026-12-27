#!/bin/sh
# The violin, its bigger sisters, the clarinet and the hall: in tune, the same twice, and a longer piece takes no more memory. Under a minute.
#   research/keel-physics/check_orchestra.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-physics; mkdir -p "$N/build"
. "$N/sources.sh"
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
make_ orchestra_checks $TESTS $ORCHESTRA "$N/programs/orchestra_checks.cap"
make_ rows_sound $T/science/real.cap $LUNGS $ORCHESTRA $LINES_ "$N/programs/rows_sound.cap"
bad=0; "$N/build/orchestra_checks" || bad=1
bytes() { CAPSTAN_GC_STATS=1 "$N/build/orchestra_checks" "$1" 2>&1 | sed -n 's/.*total_allocated=\([0-9]*\).*/\1/p'; }
short=$(bytes short); long=$(bytes long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: half a second of violin and clarinet, and two seconds: the same $short bytes allocated"
else echo "FAIL: half a second of violin and clarinet allocates '$short' bytes and two seconds '$long'"; bad=1; fi
exit $bad
