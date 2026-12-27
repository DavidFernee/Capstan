#!/bin/sh
# Broken water: its loudness, its pitch, the same twice, and a longer stroke takes no more memory. Seconds.
#   research/keel-physics/check_plash.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-physics; mkdir -p "$N/build"
. "$N/sources.sh"
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
make_ plash_checks $TESTS $PLASH "$N/programs/plash_checks.cap"
make_ plash_sound $T/science/real.cap $N/lib/orchestra/player.cap $N/lib/orchestra/hall.cap $N/lib/orchestra/echo.cap $PLASH "$N/programs/plash_sound.cap"
bad=0; "$N/build/plash_checks" || bad=1
bytes() { CAPSTAN_GC_STATS=1 "$N/build/plash_checks" "$1" 2>&1 | sed -n 's/.*total_allocated=\([0-9]*\).*/\1/p'; }
short=$(bytes short); long=$(bytes long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: half a second of broken water, and two seconds: the same $short bytes allocated"
else echo "FAIL: half a second of broken water allocates '$short' bytes and two seconds '$long'"; bad=1; fi
exit $bad
