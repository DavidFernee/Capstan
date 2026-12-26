#!/bin/sh
# Dresses the airmen: Keel's shared people (keel-athletes, with their faces, hair and hands) in uniforms cut and hung by keel-cloth, each written to a table
# that lib/aircrew.cap reads. No body is copied here: run it again when the shared ones change, and the crews change with them.
#   research/keel-1940/crew/make.sh PEOPLE CLOTH [WORK]      from the repository's root, after `make native`; about an hour, 6 GB of memory
# PEOPLE and CLOTH are the commits or branches that hold the newest of each (26 December 2026: dfd350c99 and 6a304550f). Tables go to research/keel-1940/build/crew.
set -eu
PEOPLE=$1; CLOTH=$2; WORK=${3:-$(mktemp -d)}; HERE=$(pwd); CREW=$HERE/research/keel-1940/crew; OUT=$HERE/research/keel-1940/build/crew
mkdir -p "$WORK/new/build" "$WORK/cut/build" "$OUT"
git archive "$PEOPLE" | tar -x -C "$WORK/new"; git archive "$CLOTH" | tar -x -C "$WORK/cut"
rm -rf "$WORK/new/research/keel-cloth"; cp -r "$WORK/cut/research/keel-cloth" "$WORK/new/research/keel-cloth"
cp build/capstanc* "$WORK/new/build/"; cp build/capstanc* "$WORK/cut/build/"
# The people of 1940 take the place of that library's own; its running films are not wanted.
O=$WORK/new/research/keel-cloth/onto; cp "$CREW/airmen.cap" "$O/people.cap"
sed -i -e 's| \$O/swinging.cap||' -e 's|^for p in .*; do|for p in sized_up handed_over; do|' "$O/build.sh"
(cd "$WORK/new" && sh research/keel-cloth/onto/build.sh)
(cd "$WORK/cut" && N=research/keel-cloth && . "$N/sources.sh" && mkdir -p "$N/build" &&
    build/capstanc build --release -o "$N/build/dressmaker.c" $DRAWING "$N/programs/dressmaker.cap" && ${CC:-gcc} -O2 -std=gnu11 -w -Iruntime "$N/build/dressmaker.c" -o "$N/build/dressmaker" -lm)
C=$WORK/cut/research/keel-cloth
# who_pose: 0 Spitfire, 1 Hurricane, 2 German fighter, 3 bomber pilot, 4 gunner, 5 observer; poses 0 to 5 seated, 6 climbing out, 7 falling, 8 under a parachute
cd "$WORK"; cp "$CREW/poses.csv" .
for t in 0_0 0_6 0_7 0_8 1_1 2_2 2_6 2_7 2_8 3_3 3_7 3_8 4_4 5_5; do who=${t%_*}; pose=${t#*_}
    "$WORK/new/research/keel-cloth/build/sized_up" "$who"; "$C/build/dressmaker" 117 "$pose" 70; "$WORK/new/research/keel-cloth/build/handed_over" "$who" 3600 "$pose"; mv dressed.csv "$OUT/$t.csv"
done
