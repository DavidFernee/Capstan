#!/bin/sh
# Builds every program with the native Capstan compiler (no C compiler, no other language) and runs the checks, then one style in a hundred of the
# catalogue. This script only starts Capstan programs.
#   research/keel-hair/check.sh          after `make native`, from anywhere
#   research/keel-hair/check.sh all      makes every style: an hour or more
set -eu
cd "$(dirname "$0")/../.."; . research/keel-hair/sources.sh; mkdir -p "$N/build"
for p in checks sweep list_styles sheet weather_sheet trial hello_hair portrait meter through beards; do build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$p" $DRAWN "$N/programs/$p.cap"; chmod 700 "$N/build/$p"; done
"$N/build/checks"
if [ "${1:-}" = all ]; then "$N/build/sweep" 0 1; "$N/build/through" 0 1; else "$N/build/sweep" 7 100; fi
