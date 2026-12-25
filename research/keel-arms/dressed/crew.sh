#!/bin/sh
# Dresses and poses a gun's crew for programs/firing.cap. The men and their clothes are research/keel-cloth's (#1225), which cannot be one program with the weapons, so:
#   research/keel-arms/dressed/crew.sh CLOTH GUN FROM TO STEP OUT      CLOTH: a checkout with research/keel-cloth in it and `make native` done; GUN 6 or 8; times in hundredths of a second
# writes OUT/0 to OUT/3, a folder for each man, with a figure-NNNN.csv for each moment. Copy one moment's four to where firing is started, as man-0.csv to man-3.csv.
# About half a minute a man a moment. This script only starts Capstan programs.
set -eu
cloth=$(cd "$1" && pwd); gun=$2; from=$3; to=$4; step=$5; mkdir -p "$6"; out=$(cd "$6" && pwd)
cd "$(dirname "$0")/../../.."; top=$(pwd); A=research/keel-arms; mkdir -p "$A/build" "$cloth/research/keel-cloth/build"
. "$A/sources.sh"
make_() { build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$@"; }
make_ "$A/build/crew_out" $ARMS "$A/programs/crew_out.cap"; chmod 700 "$A/build/crew_out"
cp "$A/dressed/muster.cap" "$cloth/research/keel-cloth/build/muster.cap"; cd "$cloth"; N=research/keel-cloth; . "$N/sources.sh"
make_ "$N/build/muster" $DRAWING "$N/build/muster.cap"; chmod 700 "$N/build/muster"
man() { mkdir -p "$out/$1"; cd "$out/$1"; "$top/$A/build/crew_out" "$gun" "$1" "$from" "$to"; "$cloth/$N/build/muster" "$2" "$3" "$from" "$to" "$step" 5; }
man 0 Yeomanry 11; man 1 Hussars 23; man 2 Yeomanry 37; man 3 Hussars 52
