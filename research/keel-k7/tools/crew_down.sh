#!/bin/sh
# The crew as Keel's one library of people makes them (research/keel-athletes, #1367): a table to each in build/people, from which it then
# makes the packs `crew0` to `crew7`, whole, light and first, their jackets, the harnesses of the two who go aloft, and the fourteen guests of the party with their skirts (`guest0`, `skirt0` and so on). Run it after build_packs.py and before build_game.sh; until it has
# been run build_packs.py draws them as lib/people/figure does. For a tree that has that library, or say where
# there is one: PEOPLE_TREE=/path/to/repository. Some half an hour.
set -eu
cd "$(dirname "$0")/../../.."; R=$PWD; K=$R/research/keel-k7; T=${PEOPLE_TREE:-$R}; test -f $T/research/keel-athletes/lib/barber.cap || { echo "no people at $T/research/keel-athletes"; exit 1; }
mkdir -p $K/build/people $T/build/crew
# Their polos, one table to each, cut on these bodies by research/keel-modern: say where they are, or the shirts are cut here, more plainly.
# (its `handed`, each told WHO CORNERS OPEN RAIN: a polo is `N 6000 601 0`, or 602 with two buttons undone; a jacket `N 6000 0 60`, a plainer one `N 2000 0 60`.)
if [ -n "${POLOS:-}" ]; then cp "$POLOS"/polo[0-7].csv $K/build/people/; fi
# And the jackets they wear in the rain, from the same program, whole and made plainer for a telephone (jacket0.csv, jacket0_far.csv).
if [ -n "${JACKETS:-}" ]; then cp "$JACKETS"/jacket[0-7].csv "$JACKETS"/jacket[0-7]_far.csv $K/build/people/; fi
$R/build/capstanc build --strict --release --root . -o $K/build/joints.c $(python3 $K/sources.py joints); cc -O2 -std=gnu11 -w -Iruntime $K/build/joints.c -o $K/build/joints -lm; $K/build/joints > $K/build/people/joints.txt
cp $K/people/crew_down.cap $K/people/crew_builds.cap $K/people/garment_down.cap $K/people/clothes_down.cap $K/people/suits_down.cap $R/research/keel-wardrobe/lib/tailored.cap $T/build/crew/; cd $T; N=research/keel-athletes; . $N/sources.sh; K=$R/research/keel-k7                 # that list has a K of its own
WHAT=$(python3 -I $N/whittle.py build/crew/whittled $(blind $PEOPLE) build/crew/crew_builds.cap build/crew/crew_down.cap)                       # without what is never used: the whole of it is past the compiler's limit
$R/build/capstanc build --strict --release --root . -o $K/build/crew_down.c $WHAT; cc -O2 -std=gnu11 -w -I$R/runtime $K/build/crew_down.c -o $K/build/crew_down -lm
cd $K/build/people; seq 0 21 | xargs -P4 -I{} sh -c '../crew_down {} $(sed -n "$(({}+1))p" joints.txt)'
for i in 22 24 27 28 29; do echo $i; done | xargs -P4 -I{} sh -c '../crew_down {} $(sed -n "$(({}-21))p" joints.txt)'   # five of the crew again, plainer, for Victory's boats: run build_packs.py for those afterwards
# What they wear from the shared wardrobe: trousers, or shorts, for the crew and for the guests who wear any (legs0.csv and so on, numbered as above), and jackets for those in a suit (suit0.csv, by guest).
(cd $T; . research/keel-modern/sources.sh; . research/keel/making.sh; ONLY_C=1; O=$R/research/keel-k7/build; made $O/clothes_down $PACKED build/crew/crew_builds.cap build/crew/garment_down.cap build/crew/clothes_down.cap
 made $O/suits_down $PACKED build/crew/tailored.cap build/crew/crew_builds.cap build/crew/garment_down.cap build/crew/suits_down.cap)
for i in 0 1 2 3 4 5 6 7 8 11 13 15 17; do echo $i; done | xargs -P4 -I{} sh -c '../clothes_down {} $(sed -n "$(({}+1))p" joints.txt) > legs{}.csv'
for i in 0 5 7 9; do echo $i; done | xargs -P4 -I{} sh -c '../suits_down $(({}+8)) $(sed -n "$(({}+9))p" joints.txt) > suit{}.csv'
# lib/people/made_from reads no table larger than MADE_MOST, and somebody without a table is drawn as an old figure: say so here.
MOST=$(sed -n 's/.*MADE_MOST=\([0-9]*\).*/\1/p' $K/lib/people/made_from.cap); for f in crew*.csv guest*.csv legs*.csv suit*.csv; do [ $(wc -c < $f) -lt $MOST ] || { echo "$f is larger than MADE_MOST"; exit 1; }; done
cd $R; build/capstanc build --strict --release --root . -o $K/build/crew_pack.c $(python3 $K/sources.py crew_pack); cc -O2 -std=gnu11 -w -Iruntime -DCAP_ARENA=0 $K/build/crew_pack.c -o $K/build/crew_pack-c
cd $K; mkdir -p build/light build/first; for i in 0 1 2 3 4 5 6 7; do echo "crew$i > build/crew$i.k7"; for k in light first; do echo "crew$i $k > build/$k/crew$i.k7"; done; done | xargs -P4 -I{} sh -c 'build/crew_pack-c {}'
for i in 0 1 2 3; do build/crew_pack-c harness$i > build/harness$i.k7; done; for i in 0 1 2 3 4 5 6 7; do build/crew_pack-c jacket$i > build/jacket$i.k7; build/crew_pack-c jacket$i light > build/light/jacket$i.k7; done
# A guest who wears no skirt has no pack of one.
for i in 0 1 2 3 4 5 6 7 8 9 10 11 12 13; do echo "guest$i > build/guest$i.k7"; echo "skirt$i > build/skirt$i.k7 || rm -f build/skirt$i.k7"; done | xargs -P4 -I{} sh -c 'build/crew_pack-c {}'
