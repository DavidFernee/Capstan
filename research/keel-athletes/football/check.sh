#!/bin/sh
# Builds Keel Football with the native Capstan compiler (no C compiler, no other language) and runs what can be measured.
#   research/keel-athletes/football/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../../.."; N=research/keel-athletes/football; mkdir -p "$N/build"
. "$N/sources.sh"
make_() { out=$1; shift; "${CAPSTANC:-build/capstanc-native}" native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
make_ checks $MOVES "$N/programs/checks.cap"
make_ strip $MOVES "$N/programs/strip.cap"
"$N/build/checks"
