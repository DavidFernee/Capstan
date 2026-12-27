#!/bin/sh
# Builds Keel's rowing with the native Capstan compiler, holds it to the published measurements, and puts the rowers through their training.
#   research/keel-rowing/check.sh            after `make native`, from anywhere. Lines that say NOT YET are where we are wrong; README.md says why, as far as we know.
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-rowing; mkdir -p "$N/build/whittled"; . "$N/sources.sh"; rowing_sources
. research/keel/making.sh; make_() { out=$1; shift; made "$N/build/$out" "$@"; }      # one past the compiler's limit on size is built without what it never uses
make_ checks $SKILLED $ROWS "$N/programs/checks.cap"; make_ training $SKILLED $POSSIBLE $ROWS "$N/programs/training.cap"; make_ strokes_down $SKILLED $ROWS "$N/programs/strokes_down.cap"; make_ splash_down $SKILLED $WATER $ROWS "$N/programs/splash_down.cap"
"$N/build/checks" > "$N/build/checks.txt" & one=$!
"$N/build/training"; wait $one; cat "$N/build/checks.txt"; "$N/build/splash_down" check
