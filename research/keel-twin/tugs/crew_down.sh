#!/bin/sh
# Wattle's four people, made by Keel's one library of people (research/keel-athletes) and written down as hand0.csv to hand3.csv in DIR, where her pictures are then drawn.
# Run it again whenever that library is better than it was: nothing of the people is kept here but where they stand, what they hold and what they wear.
#   PEOPLE_TREE=/path/to/repository research/keel-twin/tugs/crew_down.sh DIR [FINE]        a tree that has research/keel-athletes; FINE: 1000 as fine as can be, 2200 unless said
# A few minutes, most of it spent on letting the clothes hang. Built by way of C, which runs it several times faster.
set -eu
D=${1:?where to write them}; FINE=${2:-2200}; mkdir -p "$D"; D=$(cd "$D" && pwd); cd "$(dirname "$0")/../../.."; R=$PWD; T=${PEOPLE_TREE:-$R}; test -f "$T/research/keel-athletes/lib/anyone.cap" || { echo "no people at $T/research/keel-athletes"; exit 1; }
O=$R/research/keel-twin/build; mkdir -p "$O" "$T/build/hands"; cp "$R/research/keel-twin/people/tug_hands.cap" "$T/build/hands/"
cd "$T"; N=research/keel-athletes; . "$N/sources.sh"; "$R/build/capstanc" build --strict --release --root . -o "$O/tug_hands.c" $PHOTO build/hands/tug_hands.cap; cc -O2 -std=gnu11 -w -I"$R/runtime" "$O/tug_hands.c" -o "$O/tug_hands" -lm
cd "$D"; seq 0 3 | xargs -P2 -I{} "$O/tug_hands" {} "$FINE"
