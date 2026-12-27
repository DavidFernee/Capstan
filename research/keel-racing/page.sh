#!/bin/sh
# Makes the page: research/keel-racing/page.sh MAPS CROWD OUT      after `make native`; Python with numpy, scipy, shapely, pyarrow, pyproj and meshoptimizer.
# MAPS: a folder of Overture's open maps cut as web/site.py says. CROWD: a folder of Keel Crowds' files (research/keel-athletes/crowd), crowd_*.kfn.
# Horses take about twenty minutes and jockeys half an hour, three at a time; a jockey is half a gigabyte of text until it is packed.
set -eu
MAPS=$(cd "$1" && pwd); CROWD=$(cd "$2" && pwd); mkdir -p "$3"; OUT=$(cd "$3" && pwd); cd "$(dirname "$0")/../.."; R=research/keel-racing; B=$PWD/$R/build; W=$PWD/$R/web; mkdir -p "$B/horses" "$B/men"; . "$R/sources.sh"; racing_sources; racing_people
make_ race_down "$R/lib/race.cap" "$R/programs/race_down.cap"; make_ course_down $GROUNDS "$R/programs/course_down.cap"; make_ horse_down $STABLE "$R/programs/horse_down.cap"; make_people_ jockey_down $RIDERS "$R/programs/jockey_down.cap"
python3 -I "$W/site.py" "$MAPS" "$B/flemington.json" "$W/rail.csv"
"$B/course_down" > "$B/course.txt"; python3 "$W/course.py" "$B/flemington.json" "$B/course.txt" "$OUT/course.bin"
(cd "$W"; for d in 1 2 3 4 5 6; do "$B/race_down" $d > "$B/race$d.txt"; done); python3 "$W/races.py" "$OUT/races.bin" "$B"/race[1-6].txt
python3 "$W/fans.py" "$OUT/fans.bin" 4 "$CROWD"/crowd_*.kfn
# build, pace, moment, of how many; pace is 0 standing, 1 off the mark (one build does for all), 2 racing
(for b in 0 1 2; do echo "$b 0 0 1"; for k in $(seq 0 23); do echo "$b 2 $k 24"; done; done; for k in $(seq 0 15); do echo "0 1 $k 16"; done) | xargs -P3 -L1 sh -c '"$0/horse_down" $1 $2 $3 $4 > "$0/horses/$1_$2_$3.txt"' "$B"
for b in 0 1 2; do python3 "$W/horses.py" "$OUT/horse$b.bin" $b "$B/horses"; mkdir -p "$B/seats$b"; python3 "$W/seats.py" "$B/horses" $b "$B/seats$b/seats.csv"; done
seq 0 23 | xargs -P3 -I{} sh -c 'cd "$0/seats$(({}%3))"; "$0/jockey_down" {} > "$0/men/{}.txt"; python3 -W ignore "$1/riders.py" "$2/rider_{}.bin" "$0/men/{}.txt"; rm "$0/men/{}.txt"' "$B" "$W" "$OUT"
cp "$W/index.html" "$W"/*.js "$OUT"
for f in "$OUT"/*.bin; do gzip -9n "$f"; mv "$f.gz" "$f"; done      # squeezed; the page opens them out
