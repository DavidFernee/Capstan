#!/bin/sh
# Builds the programs with the native Capstan compiler, runs the checks, and requires the compiler to refuse what is in refused/.
#   research/keel-1940/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; H=research/keel-1940; N=research/keel-twin; mkdir -p "$H/build"
. "$H/sources.sh"
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$H/build/$out" "$@"; chmod 700 "$H/build/$out"; }
make_ report $FIGURES_1940 "$H/programs/report.cap"; make_ checks $FOUGHT_1940 "$H/programs/checks.cap"; make_ drawn_checks $DRAWN_1940 "$H/programs/drawn_checks.cap"
make_ portrait $DRAWN_1940 "$H/programs/portrait.cap"; make_ battle_film $FILMED_1940 "$H/programs/battle_film.cap"
make_ airman $DRAWN_1940 "$H/programs/airman.cap"; make_ leaving $FILMED_1940 "$H/programs/leaving.cap"; make_ crew_checks $DRAWN_1940 "$H/programs/crew_checks.cap"
"$H/build/checks"; "$H/build/drawn_checks"
# The dressed crews are too large for GitHub: crew/make.sh makes them. Without them simple stand-ins are drawn, and there is nobody to check.
if [ -f "$H/build/crew/0_0.csv" ]; then (cd "$H/build/crew" && ../crew_checks); else echo "SKIPPED: crew_checks: no crews in $H/build/crew (see crew/make.sh)"; fi
bad=0
for f in "$H"/refused/*.cap; do
    want=$(sed -n '1s|^// REFUSED: ||p' "$f")
    if said=$(build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$H/build/refused" $FOUGHT_1940 "$f" 2>&1); then echo "FAIL: accepted: $f"; bad=1
    elif printf '%s' "$said" | grep -Eq "$want"; then echo "PASS: the compiler refuses $(basename "$f" .cap | tr _ ' ')"
    else echo "FAIL: refused for another reason: $f"; printf '%s\n' "$said" | head -3; bad=1; fi
done
exit $bad
