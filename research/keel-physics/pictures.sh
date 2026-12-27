#!/bin/sh
# Draws the numbered frames of the film and its stills into build/frames, two programs at a time. About half an hour on two cores.
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-physics; mkdir -p "$N/build/frames"
. "$N/sources.sh"; drawing
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
make_ film $PICTURES $DEMOS "$N/programs/film.cap"; make_ still $DRAWING_ONLY $DEMOS "$N/programs/still.cap"
make_ aground_film $PICTURES $DEMOS $ABOARD "$N/programs/aground_film.cap"; make_ aground_still $DRAWING_ONLY $DEMOS $ABOARD "$N/programs/aground_still.cap"
make_ drive_film $PICTURES $DEMOS $ROLLING "$N/programs/drive_film.cap"
F=$N/build/film
S=$N/build/still
{ "$F" 0 1280 720 0 120; "$F" 2 1280 720 0 96; "$F" 5 1280 720 0 160; "$F" 6 1280 720 0 130; } & { "$F" 1 1280 720 0 216; "$F" 3 1280 720 0 100; "$F" 4 1280 720 0 90; "$F" 7 1280 720 0 130; }; wait
"$S" 0 230 1280 48 0 1; mv "$N/build/frames/strip_0.png" "$N/build/slope.png"; "$S" 4 560 960 24 0 1; mv "$N/build/frames/strip_0.png" "$N/build/dominoes.png"; "$S" 5 128 1280 40 0 1; mv "$N/build/frames/strip_0.png" "$N/build/wall.png"
# The Enterprize against a pile and a rock.
"$N/build/aground_film" 0 0 1280 720 40 160 & "$N/build/aground_film" 1 3 1280 720 24 140; wait
"$N/build/aground_still" 0 1 8000 1280 64 & "$N/build/aground_still" 1 1 6500 1280 64; wait
# A truck and a tracked vehicle over rough country.
"$N/build/drive_film" 0 1280 720 12 216 & "$N/build/drive_film" 1 1280 720 24 230; wait; "$N/build/drive_film" 2 1280 720 60 170
# The Abrams of #1228 on this engine's tracks: a film, and two photographs made by following light, each in two strips.
make_ abrams_film $PICTURES $DEMOS $ROLLING $ARMY "$N/programs/abrams_film.cap"; make_ abrams_still $DRAWING_ONLY $DEMOS $ROLLING $ARMY "$N/programs/abrams_still.cap"
"$N/build/abrams_film" 0 1280 720 0 300 & "$N/build/abrams_film" 1 1280 720 50 140; wait
for v in 0 2; do "$N/build/abrams_still" $v 1280 40 0 2 & "$N/build/abrams_still" $v 1280 40 1 2; wait; for k in 0 1; do mv "$N/build/frames/abrams_strip_$k.png" "$N/build/frames/abrams_still_${v}_$k.png"; done; done
# A ball and a feather, without air and in it; and the Enterprize in a short sea.
make_ drop_film $PICTURES $DEMOS "$N/lib/air.cap" "$N/lib/water.cap" "$N/programs/drop_film.cap"; make_ sea_film $RIGGED $AT_SEA $PEN "$N/programs/sea_film.cap"
"$N/build/drop_film" 1280 720 0 110; "$N/build/sea_film" 0 1280 720 0 144 & "$N/build/sea_film" 1 1280 720 0 144; wait
# Holed on a rock, and filling.
make_ holed_film $RIGGED $AT_SEA $HOLED $PEN "$N/programs/holed_film.cap"; "$N/build/holed_film" 1280 720 0 400
# At her berth in a swell.
make_ moored_film $RIGGED $AT_SEA $MOORED $PEN "$N/programs/moored_film.cap"; "$N/build/moored_film" 0 1280 720 0 144 & "$N/build/moored_film" 1 1280 720 0 144; wait
