#!/bin/sh
# Makes the page: research/keel-racing/page.sh MAPS CROWD VEHICLES PEOPLE OUT      after `make native`; Python with numpy, scipy, shapely, pyarrow, pyproj, Pillow and meshoptimizer,
# and what roads/vehicles.sh, web/cars.py and research/keel-people ask for besides.
# MAPS: a folder of Overture's open maps cut as web/site.py says. CROWD: a folder of Keel Crowds' files (research/keel-athletes/crowd), crowd_*.kfn, for how people move.
# VEHICLES, PEOPLE: checkouts of the branches that have the newest of each (README.md names them), each with the compiler built.
# Horses take about ten minutes, a jockey six and a racegoer eight, two or three at a time; a jockey is half a gigabyte of text until it is packed.
set -eu
MAPS=$(cd "$1" && pwd); CROWD=$(cd "$2" && pwd); VEHICLES=$(cd "$3" && pwd); PEOPLE=$(cd "$4" && pwd); mkdir -p "$5"; OUT=$(cd "$5" && pwd); cd "$(dirname "$0")/../.."; R=research/keel-racing; B=$PWD/$R/build; W=$PWD/$R/web; mkdir -p "$B/horses" "$B/men"; . "$R/sources.sh"; racing_sources; racing_people
make_ race_down "$R/lib/race.cap" "$R/programs/race_down.cap"; make_ course_down $GROUNDS "$R/programs/course_down.cap"; make_ horse_down $STABLE "$R/programs/horse_down.cap"; make_ sound_down $HEARD "$R/programs/sound_down.cap";
python3 -I "$W/site.py" "$MAPS" "$B/flemington.json" "$W/rail.csv"
"$B/course_down" > "$B/course.txt"; python3 "$W/course.py" "$B/flemington.json" "$B/course.txt" "$OUT/course.bin"
(cd "$W"; for d in 1 2 3 4 5 6; do "$B/race_down" $d > "$B/race$d.txt"; done); python3 "$W/races.py" "$OUT/races.bin" "$B"/race[1-6].txt
"$R/people/racegoers.sh" "$PEOPLE" "$B/people" "$B/goers" < "$R/people/racegoers.txt"; python3 "$W/goers.py" "$OUT/fans.bin" "$CROWD" "$B"/goers/*.klp
"$R/roads/vehicles.sh" "$VEHICLES" "$B/cars"; python3 "$W/cars.py" "$OUT/cars.bin" "$B/cars" road0 road1 road2 road3 road4 road5 road6 road8 road9 road10 road14 road16 rescue5 rescue6 rescue7      # in the order web/course.py has them
# build, pace, moment, of how many; pace is 0 standing, 1 off the mark (one build does for all), 2 racing
(for b in 0 1 2; do echo "$b 0 0 1"; for k in $(seq 0 23); do echo "$b 2 $k 24"; done; done; for k in $(seq 0 15); do echo "0 1 $k 16"; done) | xargs -P3 -L1 sh -c '"$0/horse_down" $1 $2 $3 $4 > "$0/horses/$1_$2_$3.txt"' "$B"
for b in 0 1 2; do python3 "$W/horses.py" "$OUT/horse$b.bin" $b "$B/horses"; mkdir -p "$B/seats$b"; python3 "$W/seats.py" "$B/horses" $b "$B/seats$b/seats.csv"; done
"$R/people/jockeys.sh" "$PEOPLE" "$B" "$B/riders"; for n in $(seq 0 23); do cp "$B/riders/$n.bin" "$OUT/rider_$n.bin"; done
for m in feet hooves breath crowd talk; do "$B/sound_down" $m > "$B/sound-$m.txt"; done; python3 "$W/sounds.py" "$OUT/sounds.bin" "$B/sound-feet.txt" "$B"/sound-hooves.txt "$B"/sound-breath.txt "$B"/sound-crowd.txt "$B"/sound-talk.txt
cp "$W/index.html" "$W"/*.js "$OUT"
python3 "$W/plait.py" "$OUT"/*.bin      # laid out to squeeze better; web/test/plait.js shows that nothing is lost
for f in "$OUT"/*.bin; do gzip -9n "$f"; mv "$f.gz" "$f"; done      # squeezed; the page opens them out
