#!/bin/sh
# Builds and checks the scenario runner, then sets it beside published records. About a minute.
#   research/keel-scenario/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; . research/keel-scenario/sources.sh; O=$PWD/$C/build; mkdir -p "$O/factory" "$O/any"
for p in scenario_checks many_runs records berlin fit_london; do build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$O/$p" $SCENARIO "$C/programs/$p.cap"; chmod 700 "$O/$p"; done
cp "$C/scenarios/factory.csv" "$O/factory/scenario.csv"; cp "$C/scenarios/any_building.csv" "$O/any/scenario.csv"
bad=0; (cd "$O/factory"; "$O/scenario_checks") || bad=1
(cd "$O/any"; "$O/records" 1 3000 > records.txt) & (cd "$O/factory"; "$O/many_runs" 1 500 each > runs.txt) & "$O/berlin"; wait
cat "$O/any/records.txt" "$O/factory/runs.txt"; exit $bad
