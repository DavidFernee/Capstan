#!/bin/sh
# Builds the programs with the native Capstan compiler, runs the checks, and requires the compiler to refuse each program in refused/ for the
# reason written on its first line. This script only starts Capstan programs.
#   research/keel-image/check.sh          after `make native`, from anywhere; about a minute
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-cloth; I=research/keel-image; mkdir -p "$I/build"
. "$I/sources.sh"
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$I/build/$out" "$@"; chmod 700 "$I/build/$out"; }
for p in image_checks wear_image found; do make_ $p $IMAGE "$I/programs/$p.cap"; done
bad=0
"$I/build/image_checks" || bad=1
for f in "$I"/refused/*.cap; do
    want=$(sed -n '1s|^// REFUSED: ||p' "$f")
    if said=$(build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$I/build/refused" $IMAGE "$f" 2>&1); then echo "FAIL: accepted: $f"; bad=1
    elif printf '%s' "$said" | grep -Fq "$want"; then echo "PASS: the compiler refuses $(basename "$f" .cap | tr _ ' ')"
    else echo "FAIL: refused for another reason: $f"; printf '%s\n' "$said" | head -3; bad=1; fi
done
exit $bad
