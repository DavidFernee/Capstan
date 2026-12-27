#!/bin/sh
# Builds the dance with the native Capstan compiler (no C compiler), and measures two short pieces of it.
#   research/keel-swan/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-swan; mkdir -p "$N/build"; ROOT=$(pwd)
. "$N/sources.sh"
# Whole, the shared people are over the native compiler's limit on size, so what a program never uses is left out of it first.
make_() { t="$N/build/trimmed/$1"; rm -rf "$t"; from=$(python3 -I "$N/trim.py" "$t" $(of_ "$1") "$N/programs/$1.cap"); mkdir -p "$t/lib/native"; cp lib/native/rt.cap "$t/lib/native/rt.cap"
    build/capstanc-native native --strict --release --root "$t" --rt lib/native/rt.cap -o "$N/build/n_$1" $from; chmod 700 "$N/build/n_$1"; }
bad=0
for p in checks still look faces heads film make shoes enliven mend crossings hems; do make_ "$p"; done
for piece in steps fall; do mkdir -p "$N/build/$piece"; cp "$N/sample/$piece.txt" "$N/build/$piece/dance.txt"; echo "$piece:"; (cd "$N/build/$piece" && "$ROOT/$N/build/n_checks") || bad=1; done
(cd "$N/build/fall" && "$ROOT/$N/build/n_hems" 0 60000 500) || bad=1
exit $bad
