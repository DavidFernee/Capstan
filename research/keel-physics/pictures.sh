#!/bin/sh
# Draws the numbered frames of the film and its stills into build/frames, two programs at a time. About half an hour on two cores.
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-physics; mkdir -p "$N/build/frames"
. "$N/sources.sh"; drawing
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
make_ film $PICTURES $DEMOS "$N/programs/film.cap"; make_ still $DRAWING_ONLY $DEMOS "$N/programs/still.cap"
F=$N/build/film
S=$N/build/still
{ "$F" 0 1280 720 0 120; "$F" 2 1280 720 0 96; "$F" 5 1280 720 0 160; } & { "$F" 1 1280 720 0 216; "$F" 3 1280 720 0 100; "$F" 4 1280 720 0 90; }; wait
"$S" 0 230 1280 48 0 1; mv "$N/build/frames/strip_0.png" "$N/build/slope.png"; "$S" 4 560 960 24 0 1; mv "$N/build/frames/strip_0.png" "$N/build/dominoes.png"; "$S" 5 128 1280 40 0 1; mv "$N/build/frames/strip_0.png" "$N/build/wall.png"
