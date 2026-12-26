#!/bin/sh
# Builds the jewels programs with the native Capstan compiler and runs the checks. This script only starts Capstan programs.
#   research/keel-jewels/check.sh          after `make native`, from anywhere; about a minute
set -eu
cd "$(dirname "$0")/../.."; J=research/keel-jewels; mkdir -p "$J/build"
. "$J/sources.sh"
for p in jewels jewel_checks; do build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$J/build/$p" $JEWELS "$J/programs/$p.cap"; chmod 700 "$J/build/$p"; done
"$J/build/jewel_checks"
