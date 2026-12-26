#!/bin/sh
# Draws the demonstration, two pictures into build/. About four minutes on two cores.
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-materials; mkdir -p "$N/build"
. "$N/sources.sh"; OURS=$MARKS; HERE=$N; N=research/keel-twin; . "$N/sources.sh"; N=$HERE
build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/drag_picture" $(printf '%s\n' $DRAWING $OURS "$N/programs/drag_picture.cap" | awk '!seen[$0]++'); chmod 700 "$N/build/drag_picture"
"$N/build/drag_picture" 1 1280 96 & "$N/build/drag_picture" 0 1280 96; wait
