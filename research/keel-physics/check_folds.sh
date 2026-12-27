#!/bin/sh
# Builds and runs the checks of metal that folds. Apart from check.sh so that it can be run alone, in under a minute. The comparisons with real tests take
# half an hour or so each: research/keel-physics/build/fold_trials 1 (to 5), after this.
#   research/keel-physics/check_folds.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-physics; mkdir -p "$N/build"
. "$N/sources.sh"
build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/fold_trials" $TESTS "$N/lib/folds.cap" "$N/programs/fold_trials.cap"; chmod 700 "$N/build/fold_trials"
bad=0
"$N/build/fold_trials" || bad=1
bytes() { CAPSTAN_GC_STATS=1 "$N/build/$1" "$2" 2>&1 | sed -n 's/.*total_allocated=\([0-9]*\).*/\1/p'; }
short=$(bytes fold_trials short); long=$(bytes fold_trials long)
if [ -n "$short" ] && [ "$short" = "$long" ]; then echo "PASS: a tube folding, 70 steps and 700: the same $short bytes allocated"
else echo "FAIL: a tube folding, 70 steps allocate '$short' bytes and 700 '$long'"; bad=1; fi
exit $bad
