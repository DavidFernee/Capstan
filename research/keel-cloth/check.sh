#!/bin/sh
# Builds every program with the native Capstan compiler (no C compiler, no other language), runs the checks, and requires the compiler to
# refuse each program in refused/ for the reason written on its first line. This script only starts Capstan programs.
#   research/keel-cloth/check.sh          after `make native`, from anywhere; allow an hour or more
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-cloth; mkdir -p "$N/build"
. "$N/sources.sh"
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
for p in checks hello_cloth pictures film; do make_ $p $DRAWING "$N/programs/$p.cap"; done
make_ march $DRAWING "$N/programs/march.cap"
make_ portrait $DRAWING "$N/programs/portrait.cap"
make_ undone $DRAWING "$N/programs/undone.cap"
make_ bras $DRAWING "$N/programs/bras.cap"; make_ swim $DRAWING "$N/programs/swim.cap"; make_ sizes $DRAWING "$N/programs/sizes.cap"
make_ swatches $DRAWING "$N/programs/swatches.cap"
make_ support $DRAWING "$N/programs/support.cap"; make_ catalogue $DRAWING "$N/programs/catalogue.cap"; make_ fabric_near $DRAWING "$N/programs/fabric_near.cap"; make_ cloth_near $DRAWING "$N/programs/cloth_near.cap"
make_ finery $DRAWING "$N/programs/finery.cap"; make_ gowns $DRAWING "$N/programs/gowns.cap"; make_ finery_checks $DRAWING "$N/programs/finery_checks.cap"; make_ house $DRAWING "$N/programs/house.cap"
make_ pattern_book $DRAWING "$N/programs/pattern_book.cap"
make_ dressmaker $DRAWING "$N/programs/dressmaker.cap"
make_ worn $DRAWING "$N/programs/worn.cap"
make_ mounts $DRAWING "$N/programs/mounts.cap"
make_ uniforms $DRAWING $WORDS "$N/programs/uniforms.cap"
"$N/build/checks"
"$N/build/finery_checks"
bad=0
for f in "$N"/refused/*.cap; do
    want=$(sed -n '1s|^// REFUSED: ||p' "$f")
    if said=$(build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/refused" $DRAWING "$f" 2>&1); then echo "FAIL: accepted: $f"; bad=1
    elif printf '%s' "$said" | grep -Eq "$want"; then echo "PASS: the compiler refuses to $(basename "$f" .cap | tr _ ' ')"
    else echo "FAIL: refused for another reason: $f"; printf '%s\n' "$said" | head -3; bad=1; fi
done
exit $bad
