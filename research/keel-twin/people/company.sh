#!/bin/sh
# Writes down a ship's company, one after another: crew0.csv and on, in research/keel-twin/build/company, for programs/photo.     sh research/keel-twin/people/company.sh [HOW MANY AT ONCE] [FINE]      (each needs 5 GB or more for a moment, so two at once on 16 GB)
# Everybody is a different person of keel-athletes' `anyone`. Run it again after the shared people, their hair, clothes or ways of standing have been changed, and every ship has the new ones.
set -eu
cd "$(dirname "$0")/../../.."
B=$PWD/research/keel-twin/build; AT_ONCE=${1:-2}; FINE=${2:-2000}
[ -x "$B/on_deck" ] && [ -x "$B/on_feet" ] || { echo "build people/on_deck and people/on_feet first (check.sh does)"; exit 1; }
mkdir -p "$B/company"
# who, what they are about (0 at ease, 1 walking, 2 and 3 looking out to one side or the other), and what they wear (people/navy_dress: 0 working dress, 1 for the cold, 2 to 5 the colours of a flight deck)
COMPANY="1204:0:0 1519:0:0 933:0:1 68:1:0 1690:1:0 1377:1:1 2051:1:0 2733:2:0 2290:2:0 3112:3:0 721:0:0
377:0:2 846:0:5 455:0:3 2604:0:2 1822:1:2 3345:1:2 1093:2:2 2957:3:4 584:3:5"
make_one() {
    d="$B/company/$1"; mkdir -p "$d"; cd "$d"
    who=${2%%:*}; rest=${2#*:}; doing=${rest%:*}; wears=${rest#*:}
    "$B/on_feet" "$who" "$doing" && "$B/on_deck" "$who" "$doing" "$FINE" "$1" "$wears" > said.txt && mv "crew$1.csv" ..
}
rm -f "$B"/company/crew*.csv
i=0
for one in $COMPANY; do
    (make_one "$i" "$one" || echo "crew$i ($one) was not made: again later, alone") &
    i=$((i + 1))
    [ $((i % AT_ONCE)) -ne 0 ] || wait
done
wait
# Some need twice the memory of others: whoever there was no room for is made with nobody beside them.
i=0
for one in $COMPANY; do
    [ -f "$B/company/crew$i.csv" ] || (make_one "$i" "$one") || echo "crew$i ($one) was not made"
    i=$((i + 1))
done
ls "$B/company"/crew*.csv | wc -l
