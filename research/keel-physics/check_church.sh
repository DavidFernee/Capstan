#!/bin/sh
# The echoes of great buildings, against one that was measured. Seconds.
#   research/keel-physics/check_church.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-physics; mkdir -p "$N/build"
. "$N/sources.sh"
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
make_ church_checks $TESTS $CHURCH "$N/programs/church_checks.cap"
make_ echoes $T/science/real.cap $CHURCH "$N/programs/echoes.cap"
"$N/build/church_checks"
