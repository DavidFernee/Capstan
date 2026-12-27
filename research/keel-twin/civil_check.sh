#!/bin/sh
# Builds the civil programs with the native Capstan compiler and runs their checks. Kept apart from check.sh, which it does not need.
#   research/keel-twin/civil_check.sh        after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-twin; mkdir -p "$N/build"
. "$N/sources.sh"
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
make_ civil_checks $CIVIL "$N/programs/civil_checks.cap"; make_ liner_photo $CIVIL "$N/programs/liner_photo.cap"; make_ port_photo $CIVIL "$N/programs/port_photo.cap"; make_ liner_sheet $CIVIL_SHEET "$N/programs/liner_sheet.cap"
"$N/build/civil_checks"
