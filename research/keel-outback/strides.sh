#!/bin/sh
# How each of the nine stands and walks, worked out by the rules everybody in Keel stands and walks by (keel-athletes' lib/afoot, at the commit in people-from) and packed into ways.cap for the game to play.
# Run it again when people-from or the list of people in people.cap changes; about a minute. Running is not covered by those rules yet, and stays the game's own.
set -eu
cd "$(dirname "$0")/../.."; top=$PWD; G=research/keel-outback; S=build/shared-people
[ "$(git -C $S rev-parse HEAD)" = "$(cut -d' ' -f1 $G/people-from)" ] || sh $G/people.sh
R=$S/build/outback/roles.cap
# Who they are, from the one list in people.cap; where they come from and how their hair is cut make no difference to a walk.
sed -n '/^export struct Role_/,/^    return p;}/p' $G/people.cap > $R
for w in $(grep -o '\(place:\|p\.place=\|cut:\|p\.cut=\)[A-Z_]*' $R | sed 's/.*[:=]//' | sort -u); do echo "const int $w=0;"; done >> $R
cp $G/programs/strides.cap $S/build/outback/strides.cap; cd $S; N=research/keel-athletes; . $N/sources.sh
"$top/build/capstanc" build -o "$top/build/outback-strides.c" $MOVING $FOOTWORK $BRAWN $WALKED $AFOOT build/outback/roles.cap build/outback/strides.cap
cd "$top"; cc -O2 -w -std=gnu11 -Iruntime build/outback-strides.c -o build/outback-strides -lm
for i in 0 1 2 3 4 5 6 7 8; do python3 -I -S bin/capstan-launch build/outback-strides $i > build/outback-strides-$i.txt; done
python3 -I $G/strides.py build/outback-strides-?.txt > $G/ways.cap
