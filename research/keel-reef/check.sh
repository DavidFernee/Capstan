#!/bin/sh
# Builds every Keel reef program with the native Capstan compiler and runs what can be measured.
#   research/keel-reef/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."
. research/keel-reef/sources.sh
mkdir -p "$REEF/build"
make_() {
    out=$1
    shift
    build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$REEF/build/$out" "$@"
    chmod 700 "$REEF/build/$out"
}
bad=0
make_ water_checks $REEF_PEOPLE $WATER "$REEF/programs/reef_tally.cap" "$REEF/programs/water_checks.cap"
"$REEF/build/water_checks" || bad=1
make_ dive_checks $REEF_PEOPLE $WATER $DIVE "$REEF/programs/reef_tally.cap" "$REEF/programs/dive_checks.cap"
"$REEF/build/dive_checks" || bad=1
# The pictures are only built here: a finished one takes from minutes to most of an hour.
make_ reef_view $REEF_PEOPLE $SEAS "$REEF/programs/reef_view.cap"
make_ boat_view $REEF_PEOPLE $SEAS $BOAT "$REEF/programs/boat_view.cap"
make_ diver_view $REEF_PEOPLE $SEAS $DIVE $GEAR "$REEF/programs/diver_view.cap"
exit $bad
