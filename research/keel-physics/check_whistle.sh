#!/bin/sh
# An umpire's whistle, with the pea and without: its note, its loudness, the pea's trill, the breath it takes, the same twice, and a longer blast takes no more memory. Seconds.
#   research/keel-physics/check_whistle.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-physics; mkdir -p "$N/build"
. "$N/sources.sh"
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
make_ whistle_checks $TESTS $LUNGS $WHISTLE "$N/programs/whistle_checks.cap"
make_ whistle_sound $T/science/real.cap $LUNGS $WHISTLE "$N/programs/whistle_sound.cap"
bad=0; "$N/build/whistle_checks" || bad=1
bytes() { CAPSTAN_GC_STATS=1 "$N/build/whistle_checks" "$1" 2>&1 | sed -n 's/.*total_allocated=\([0-9]*\).*/\1/p'; }
short=$(bytes short); long=$(bytes long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: half a second of two whistles, and two seconds: the same $short bytes allocated"
else echo "FAIL: half a second of two whistles allocates '$short' bytes and two seconds '$long'"; bad=1; fi
exit $bad
