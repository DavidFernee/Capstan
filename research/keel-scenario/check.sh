#!/bin/sh
# Builds and checks the scenario runner, then sets it beside published records. About ten minutes the first time (windy buildings are slow to work out), four after that.
#   research/keel-scenario/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; . research/keel-scenario/sources.sh; O=$PWD/$C/build; mkdir -p "$O/factory" "$O/any" "$O/placesd"
for p in scenario_checks many_runs records berlin fit_london tables places; do build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$O/$p" $SCENARIO "$C/programs/$p.cap"; chmod 700 "$O/$p"; done
cp "$C/scenarios/factory.csv" "$O/factory/scenario.csv"; cp "$C/scenarios/any_building.csv" "$O/any/scenario.csv"
# the buildings, worked out again only when the code they come from has changed
now=$(cat research/keel-twin/lib/science/real.cap research/keel-fire/lib/*.cap "$C/lib/premises.cap" "$C/programs/tables.cap" | sha256sum)
if [ "$now" != "$(cat "$O/tables.sum" 2>/dev/null || true)" ]; then
  for i in 0 1 2 3; do mkdir -p "$O/part$i"; (cd "$O/part$i"; "$O/tables" $i 4 3 > log.txt) & done; wait
  for i in 0 1 2 3; do tail -n +2 "$O/part$i/numbers.csv"; done | tr -d '\r' > "$O/tables.txt"; echo "$now" > "$O/tables.sum"
fi
cp "$O/tables.txt" "$O/factory/"; cp "$O/tables.txt" "$O/any/"
cp "$C/scenarios/any_building.csv" "$O/placesd/scenario.csv"; cp "$O/tables.txt" "$C/records/places-odd.csv" "$C"/scenarios/places/*.csv "$C"/scenarios/water/*.csv "$O/placesd/"
bad=0; (cd "$O/factory"; "$O/scenario_checks") > "$O/checks.txt" & one=$!
(cd "$O/any"; "$O/records" 1 3000 > records.txt) & (cd "$O/factory"; "$O/many_runs" 1 500 each > runs.txt) & wait $one || bad=1; wait
(cd "$O/placesd"; for i in 0 1 2 3 4 5; do echo $i; done | xargs -P 4 -I N sh -c '"$0" 1 300 N 6 > placesN.txt' "$O/places")
cat "$O/checks.txt"; "$O/berlin"; cat "$O/any/records.txt" "$O/factory/runs.txt"; head -1 "$O/placesd/places0.txt"; sed -n 2p -s "$O"/placesd/places[0-5].txt; sed -n 3p "$O/placesd/places0.txt"; for i in 0 1 2 3 4 5; do tail -n +4 "$O/placesd/places$i.txt"; done; exit $bad
