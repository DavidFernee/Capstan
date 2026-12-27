#!/bin/sh
# A grand piano and an upright: in tune, the hammers, dampers and pedals as they must be, the same twice, and a longer piece takes no more memory. About a minute.
#   research/keel-physics/check_piano.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-physics; mkdir -p "$N/build"
. "$N/sources.sh"
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
make_ piano_checks $TESTS $PIANO "$N/programs/piano_checks.cap"
make_ piano_sound $T/science/real.cap $PIANO $LINES_ "$N/programs/piano_sound.cap"
bad=0; "$N/build/piano_checks" || bad=1
bytes() { CAPSTAN_GC_STATS=1 "$N/build/piano_checks" "$1" 2>&1 | sed -n 's/.*total_allocated=\([0-9]*\).*/\1/p'; }
short=$(bytes short); long=$(bytes long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: half a second of a chord, and two seconds: the same $short bytes allocated"
else echo "FAIL: half a second of a chord allocates '$short' bytes and two seconds '$long'"; bad=1; fi
# The same from a file and piped in as the hands play.
printf 'piano grand\n0 sustain 1000\n10 key 50 700 400 0\n12 key 66 500 300 0\n350 sustain 0\n' > "$N/build/piped.txt"
file=$(python3 bin/capstan-launch "$N/build/piano_sound" "$N/build/piped.txt" 1000 recital | cksum); pipe=$("$N/build/piano_sound" - 1000 recital < "$N/build/piped.txt" | cksum)
if [ "$file" = "$pipe" ] && [ "${file#* }" -gt 100000 ]; then echo "PASS: read from a file or piped in, the same sound"; else echo "FAIL: from a file $file, piped in $pipe"; bad=1; fi
exit $bad
