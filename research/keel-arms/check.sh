#!/bin/sh
# Builds every program with the native Capstan compiler (no C compiler, no other language) and runs the checks.
#   research/keel-arms/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; A=research/keel-arms; mkdir -p "$A/build"
. "$A/sources.sh"
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$A/build/$out" "$@"; chmod 700 "$A/build/$out"; }
make_ arms_checks $ARMS "$A/programs/arms_checks.cap"; make_ plate $ARMS "$A/programs/plate.cap"; make_ firing $ARMS "$A/programs/firing.cap"; make_ crew_out $ARMS "$A/programs/crew_out.cap"; make_ together $TOGETHER "$A/programs/together.cap"
"$A/build/arms_checks"; "$A/build/together"
