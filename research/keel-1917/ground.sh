#!/bin/sh
# The charge from the ground, from the battle to the pictures: ground.sh FIRST LAST WIDE VIEW        after check.sh, which builds the programs. Writes build/pictures/ground-0000.png and so on.
# VIEW 0 looks down the line, 1 is close beside the first man, 2 is his face, 3 is square on to his near side. WIDE is 1280 at most. The twelve men take about eight hours on one processor, and are kept, 5 GB of them; each picture takes a minute or more.
# Memory grows from one picture to the next, so they are drawn two at a time; do not run two of these at once in less than 8 GB. Everything here is Capstan; join the pictures with what you like.
set -eu
cd "$(dirname "$0")/../.."; D=$PWD/research/keel-1917/build; mkdir -p "$D/pictures"; cd "$D/pictures"
for h in 00 01 02 03 04 05 06 07 08 09 10 11; do [ -f "$h/man-23-2.csv" ] && continue; w=${h#0}; mkdir -p "$h"; cell=9; case $h in 03|08|01) cell=3;; esac; ( cd "$h"; ../../backs "$w" 9500; ../../blade; ../../measured "$w"; ../../gallopers "$w" 0 24; ../../riders "$w" 0 24; ../../arming 0 24; ../../fitting "$w" 9500 0 24 $cell; rm going-*.csv rider-*.csv chest-*.csv ); done
files=13; [ "$4" = 1 ] && files=4
../muster 900 330 120 34; i=$1; while [ "$i" -le "$2" ]; do e=$((i+1)); [ "$e" -gt "$2" ] && e=$2; ../ground "$i" "$e" 1 "$3" $files 26 "$4"; i=$((e+1)); done
