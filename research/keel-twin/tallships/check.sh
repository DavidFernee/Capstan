#!/bin/sh
# Builds the tall ship programs with the native Capstan compiler and runs their checks.
#   research/keel-twin/tallships/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../../.."; N=research/keel-twin; mkdir -p "$N/build"
. "$N/sources.sh"; . "$N/tallships/sources.sh"
for p in tallship_checks tallship_photo; do
    build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$p" $TALLSHIPS "$N/programs/$p.cap"; chmod 700 "$N/build/$p"
done
"$N/build/tallship_checks"
