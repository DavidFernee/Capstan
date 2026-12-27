#!/bin/sh
# Builds and checks the scenario runner, then sets it beside published records. About two minutes the first time, one after that.
#   research/keel-scenario/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; . research/keel-scenario/sources.sh; O=$PWD/$C/build; mkdir -p "$O/factory" "$O/any"
for p in scenario_checks many_runs records berlin fit_london tables; do build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$O/$p" $SCENARIO "$C/programs/$p.cap"; chmod 700 "$O/$p"; done
cp "$C/scenarios/factory.csv" "$O/factory/scenario.csv"; cp "$C/scenarios/any_building.csv" "$O/any/scenario.csv"
# the buildings, worked out again only when the code they come from has changed
now=$(cat $SCENARIO "$C/programs/tables.cap" | sha256sum)
if [ "$now" != "$(cat "$O/tables.sum" 2>/dev/null || true)" ]; then
  for i in 0 1 2 3; do mkdir -p "$O/part$i"; (cd "$O/part$i"; "$O/tables" $i 4) & done; wait
  for i in 0 1 2 3; do tail -n +2 "$O/part$i/numbers.csv"; done | tr -d '\r' > "$O/tables.txt"; echo "$now" > "$O/tables.sum"
fi
cp "$O/tables.txt" "$O/factory/"; cp "$O/tables.txt" "$O/any/"
bad=0; (cd "$O/factory"; "$O/scenario_checks") > "$O/checks.txt" & one=$!
(cd "$O/any"; "$O/records" 1 3000 > records.txt) & (cd "$O/factory"; "$O/many_runs" 1 500 each > runs.txt) & wait $one || bad=1; wait
cat "$O/checks.txt"; "$O/berlin"; cat "$O/any/records.txt" "$O/factory/runs.txt"; exit $bad
