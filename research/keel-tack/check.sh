#!/bin/sh
# Builds every program with the native Capstan compiler (no C compiler, no other language) and runs the checks.
#   research/keel-tack/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; T=research/keel-tack; mkdir -p "$T/build"
. "$T/sources.sh"
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$T/build/$out" "$@"; chmod 700 "$T/build/$out"; }
make_ tack_checks $TACK "$T/programs/tack_checks.cap"; make_ saddled $TACK "$T/programs/saddled.cap"
make_ perch $TACK "$T/programs/perch.cap"; make_ mounted $TACK "$T/programs/mounted.cap"
"$T/build/tack_checks"
