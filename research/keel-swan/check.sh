#!/bin/sh
# Builds the dance with the native Capstan compiler (no C compiler, no other language), and measures two short pieces of it.
#   research/keel-swan/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-swan; mkdir -p "$N/build"; ROOT=$(pwd)
. "$N/sources.sh"
make_() { out=$1; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/n_$out" $STAGE "$N/programs/$out.cap"; chmod 700 "$N/build/n_$out"; }
bad=0
for p in checks still look faces film; do make_ "$p"; done
for piece in steps fall; do mkdir -p "$N/build/$piece"; cp "$N/sample/$piece.txt" "$N/build/$piece/dance.txt"; echo "$piece:"; (cd "$N/build/$piece" && "$ROOT/$N/build/n_checks") || bad=1; done
exit $bad
