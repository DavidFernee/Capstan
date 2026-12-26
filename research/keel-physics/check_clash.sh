#!/bin/sh
# Builds and runs the checks of cars that crumple, live: walls, posts, empty space, and twelve staged crashes of real cars.
#   research/keel-physics/check_clash.sh          after `make native`, from anywhere, in about a minute
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-physics; mkdir -p "$N/build"
. "$N/sources.sh"
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
make_ clash_checks $TESTS $CLASHES "$N/programs/clash_checks.cap"; make_ staged_trials $TESTS $CLASHES "$N/programs/staged_trials.cap"
"$N/build/clash_checks"
