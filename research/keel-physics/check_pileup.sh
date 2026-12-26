#!/bin/sh
# Trains run into one another, into a car and into the buffers: what must always hold, and what comes of real wrecks; and a crash test dummy before a tram. Under a minute.
#   research/keel-physics/check_pileup.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-physics; mkdir -p "$N/build"
. "$N/sources.sh"
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
make_ pileup_checks $TESTS $PILEUP "$N/programs/pileup_checks.cap"
make_ pileup_trials $T/science/real.cap $PILEUP "$N/programs/pileup_trials.cap"
make_ dummy_trials $TESTS "$N/lib/dummy.cap" "$N/programs/dummy_trials.cap"
bad=0
"$N/build/pileup_trials" > "$N/build/pileup_trials.txt" & trials=$!
"$N/build/pileup_checks" || bad=1
wait $trials || bad=1
"$N/build/dummy_trials" || bad=1
cat "$N/build/pileup_trials.txt"
bytes() { CAPSTAN_GC_STATS=1 "$N/build/$1" "$2" 2>&1 | sed -n 's/.*total_allocated=\([0-9]*\).*/\1/p'; }
short=$(bytes pileup_checks short); long=$(bytes pileup_checks long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: trains folding on a bend, 2 seconds and 6: the same $short bytes allocated"
else echo "FAIL: trains folding on a bend, 2 seconds allocate '$short' bytes and 6 '$long'"; bad=1; fi
exit $bad
