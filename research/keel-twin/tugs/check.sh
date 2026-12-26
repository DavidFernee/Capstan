#!/bin/sh
# Builds the steam tug's programs with the native Capstan compiler and runs her checks.
#   research/keel-twin/tugs/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../../.."; N=research/keel-twin; mkdir -p "$N/build"
. "$N/sources.sh"; . "$N/tallships/sources.sh"; . "$N/tugs/sources.sh"
for p in tug_checks tug_photo tug_engine tug_engine_film; do
    build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$p" $TUGS "$N/programs/$p.cap"; chmod 700 "$N/build/$p"
done
"$N/build/tug_checks"
