#!/bin/sh
# Draws the numbered frames of the stage 1 film and its still into build/frames, two programs at a time. About 15 minutes on two cores.
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-physics; mkdir -p "$N/build/frames"
. "$N/sources.sh"; drawing
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
make_ film $PICTURES $DEMOS "$N/programs/film.cap"; make_ still $DRAWING_ONLY $DEMOS "$N/programs/still.cap"
F=$N/build/film
{ "$F" 0 1280 720 0 120; "$F" 2 1280 720 0 96; } & "$F" 1 1280 720 0 216; wait
"$N/build/still" 0 230 1280 48 0 2 & "$N/build/still" 0 230 1280 48 1 2; wait
