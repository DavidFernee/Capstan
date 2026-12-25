#!/bin/sh
# Builds Keel's hands with the native Capstan compiler (no C compiler, no other language), runs what can be measured, and requires the
# compiler to refuse each program in refused/ for the reason on its first line.
#   research/keel-hands/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-hands; mkdir -p "$N/build"
. "$N/sources.sh"
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
bad=0
make_ checks $SEEN "$N/programs/checks.cap"; "$N/build/checks" || bad=1
make_ hands $SEEN "$N/programs/hands.cap"
make_ chopin $PIANO "$N/programs/chopin.cap"
for f in "$N"/refused/*.cap; do
    want=$(sed -n '1s|^// REFUSED: ||p' "$f")
    if said=$(build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/refused" $MOVING "$f" 2>&1); then echo "FAIL: accepted: $f"; bad=1
    elif printf '%s' "$said" | grep -Eq "$want"; then echo "PASS: the compiler refuses to $(basename "$f" .cap | tr _ ' ')"
    else echo "FAIL: refused for another reason: $f"; printf '%s\n' "$said" | head -3; bad=1; fi
done
exit $bad
