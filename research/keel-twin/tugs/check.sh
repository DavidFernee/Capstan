#!/bin/sh
# Builds the steam tug's programs with the native Capstan compiler and runs her checks.
#   research/keel-twin/tugs/check.sh          after `make native`, from anywhere
#   research/keel-twin/tugs/check.sh DIR      her crew as well, from the tables that tugs/crew_down.sh wrote in DIR
set -eu
D=${1:-}; [ -z "$D" ] || D=$(cd "$D" && pwd)
cd "$(dirname "$0")/../../.."; N=research/keel-twin; mkdir -p "$N/build"
. "$N/sources.sh"; . "$N/tallships/sources.sh"; . "$N/tugs/sources.sh"
for p in tug_checks tug_photo tug_engine tug_engine_film tug_crew_checks; do
    build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$p" $TUGS "$N/programs/$p.cap"; chmod 700 "$N/build/$p"
done
"$N/build/tug_checks"
if [ -n "$D" ]; then B=$PWD/$N/build; for i in 0 1 2 3; do echo $i; done | (cd "$D" && xargs -P2 -n1 "$B/tug_crew_checks"); fi
