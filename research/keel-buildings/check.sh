#!/bin/sh
# Builds and runs the checks of breaking buildings: every kind of building, then the comparison with published tests, a struck pillar, first by itself and then standing in a World, and a light aircraft set down as NASA set three down. Under a minute on four processors.
#   research/keel-buildings/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; . research/keel-buildings/sources.sh; O=$H/build; mkdir -p "$O"
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$O/$out" "$@"; chmod 700 "$O/$out"; }
make_ building_checks $ENGINE "$P/programs/trials.cap" "$P/programs/tester.cap" $HOUSES "$H/programs/building_checks.cap"
make_ strength_trials $ENGINE "$P/programs/trials.cap" "$P/programs/tester.cap" $HOUSES "$H/programs/strength_trials.cap"
make_ pillar_checks $ENGINE "$P/programs/trials.cap" "$P/programs/tester.cap" "$H/lib/pillar.cap" "$H/programs/pillar_checks.cap"
make_ upright_checks $ENGINE "$P/programs/trials.cap" "$P/programs/tester.cap" $HOUSES "$H/lib/trial.cap" "$H/programs/upright_checks.cap"
make_ craft_checks $ENGINE "$P/programs/trials.cap" "$P/programs/tester.cap" $HOUSES "$H/programs/craft_checks.cap"
# 0 to 4: the kinds of building; 9: what does not depend on the kind. At the same time, for each is its own program.
bad=0; for k in 0 1 2 3 4 9; do "$O/building_checks" $k > "$O/checks$k" 2>&1 & eval "p$k=$!"; done
"$O/strength_trials" > "$O/strengths" 2>&1 || bad=1
"$O/pillar_checks" || bad=1
"$O/upright_checks" || bad=1
"$O/craft_checks" || bad=1
for k in 0 1 2 3 4 9; do eval "wait \$p$k" || bad=1; cat "$O/checks$k"; done; cat "$O/strengths"
exit $bad
