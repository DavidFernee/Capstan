#!/bin/sh
# Builds every Keel reef program with the native Capstan compiler and runs what can be measured.
#   research/keel-reef/check.sh          after `make native`, from anywhere
# The three that draw go through C, which makes them several times quicker to run: that needs musl-tools.
set -eu
cd "$(dirname "$0")/../.."
. research/keel-reef/sources.sh
. research/keel/making.sh
B="$REEF/build"
mkdir -p "$B"
bad=0
made "$B/water_checks" $PEOPLE $WATER "$REEF/programs/reef_tally.cap" "$REEF/programs/water_checks.cap"
"$B/water_checks" || bad=1
made "$B/dive_checks" $PEOPLE $WATER $DIVE "$REEF/programs/reef_tally.cap" "$REEF/programs/dive_checks.cap"
"$B/dive_checks" || bad=1
# The pictures are only built here: a finished one takes from minutes to most of an hour.
ONLY_C=1
made "$B/reef_view" $PEOPLE $SEAS "$REEF/programs/reef_view.cap"
made "$B/boat_view" $PEOPLE $SEAS $DIVE $BOAT "$REEF/programs/boat_view.cap"
made "$B/diver_view" $PEOPLE $SEAS $DIVE $GEAR "$REEF/programs/diver_view.cap"
exit $bad
