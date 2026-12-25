#!/bin/sh
# The charge from the ground, from the battle to the pictures: ground.sh FIRST LAST WIDE        after check.sh, which builds the programs. Writes build/pictures/ground-0000.png and so on.
# The men take about ten minutes and are kept; each picture 960 wide takes over a minute. Memory grows from one picture to the next, past 4 GB by the sixth, so they are drawn three at a time. Everything here is Capstan; join the pictures with what you like.
set -eu
cd "$(dirname "$0")/../.."; D=$PWD/research/keel-1917/build; mkdir -p "$D/pictures"; cd "$D/pictures"
T=research/keel-tack; ( cd ../../../..; . "$T/sources.sh"; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$D/perch" $TACK "$T/programs/perch.cap"; chmod 700 "$D/perch" )
for h in 00 01 02 03 04 05 06 07 08 09 10 11; do [ -f "man-$h.csv" ] && continue; w=${h#0}; ../perch "$w" 1; ../sitters "$w" 3; mv figure.csv "figure-$h.csv"; ../fitting "$w"; done
../muster 900 330 120 34; i=$1; while [ "$i" -le "$2" ]; do e=$((i+2)); [ "$e" -gt "$2" ] && e=$2; ../ground "$i" "$e" 1 "$3" 13 30; i=$((e+1)); done
