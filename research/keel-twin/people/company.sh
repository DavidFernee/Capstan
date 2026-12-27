#!/bin/sh
# Writes down a ship's company, one after another: crew0.csv and on, in research/keel-twin/build/company, for programs/photo.     sh research/keel-twin/people/company.sh [HOW MANY AT ONCE] [FINE]      (each needs up to 4 GB for a moment)
# Everybody is a different person of keel-athletes' `anyone`. Run it again after the shared people, their hair, clothes or ways of standing have been changed, and every ship has the new ones.
set -eu
cd "$(dirname "$0")/../../.."
B=$PWD/research/keel-twin/build; AT_ONCE=${1:-3}; FINE=${2:-2000}
[ -x "$B/on_deck" ] && [ -x "$B/on_feet" ] || { echo "build people/on_deck and people/on_feet first (check.sh does)"; exit 1; }
mkdir -p "$B/company"
# who, and what they are about: 0 at ease, 1 walking, 2 and 3 looking out to one side or the other
COMPANY="1204:0 377:2 2051:1 846:3 1519:0 68:1 2733:2 933:0 1690:1 3112:3 455:0 2290:2 1377:1 721:0"
i=0
for one in $COMPANY; do
    (
        d="$B/company/$i"; mkdir -p "$d"; cd "$d"
        "$B/on_feet" "${one%:*}" "${one#*:}" && "$B/on_deck" "${one%:*}" "${one#*:}" "$FINE" "$i" > said.txt && mv "crew$i.csv" .. || echo "crew$i ($one) was not made"
    ) &
    i=$((i + 1))
    [ $((i % AT_ONCE)) -ne 0 ] || wait
done
wait
ls "$B/company"/crew*.csv | wc -l
