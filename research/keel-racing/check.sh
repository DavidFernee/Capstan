#!/bin/sh
# Builds Keel's racing with the native Capstan compiler and holds the race to published ones.
#   research/keel-racing/check.sh            after `make native`, from anywhere; under a minute. NOT YET marks where we are wrong.
set -eu
cd "$(dirname "$0")/../.."; R=research/keel-racing; mkdir -p "$R/build"; . "$R/sources.sh"; racing_sources; racing_people
make_ race_checks "$R/lib/race.cap" "$R/programs/race_checks.cap" & a=$!
make_ race_down "$R/lib/race.cap" "$R/programs/race_down.cap" & b=$!
make_ course_down $GROUNDS "$R/programs/course_down.cap" & c=$!
make_ horse_down $STABLE "$R/programs/horse_down.cap" & d=$!
make_ sound_down $HEARD "$R/programs/sound_down.cap" & g=$!
make_ gallop_checks $HORSES research/keel-twin/programs/gallop_checks.cap & e=$!
make_people_ jockey_down $RIDERS "$R/programs/jockey_down.cap" 2> "$R/build/jockey_down.txt" || { cat "$R/build/jockey_down.txt"; exit 1; }
make_people_ perch_checks $RIDERS "$R/programs/perch_checks.cap" 2> "$R/build/perch_checks.txt" || { cat "$R/build/perch_checks.txt"; exit 1; }
wait $a; wait $b; wait $c; wait $d; wait $e; wait $g
"$R/build/course_down" | awk '$1=="q"{q++} $1=="s"{s++} $1=="w"{w++} END{print "Flemington: " q " pieces, " s " more in the barrier, " w " people"; exit !(q>15000 && s>300 && w>20000)}'
"$R/build/gallop_checks"
"$R/build/perch_checks"
cd "$R/web"; ../build/race_checks
