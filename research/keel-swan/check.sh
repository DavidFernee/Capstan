#!/bin/sh
# Builds the dance with the native Capstan compiler (no C compiler, no other language), and measures two short pieces of it.
#   research/keel-swan/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-swan; mkdir -p "$N/build"; ROOT=$(pwd)
. "$N/sources.sh"
# What is only measured needs no theatre and no files of its own, and with them it would be over the native compiler's limit on size.
MEASURED=""; for f in $STAGE; do case "$f" in */scenery.cap|*/playhouse.cap|*/told.cap|*/told_skin.cap|*/keep.cap) ;; *) MEASURED="$MEASURED $f";; esac; done
make_() { out=$1; from=$STAGE; if [ "$out" = checks ]; then from=$MEASURED; fi; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/n_$out" $from "$N/programs/$out.cap"; chmod 700 "$N/build/n_$out"; }
bad=0
for p in checks still look faces film; do make_ "$p"; done
for piece in steps fall; do mkdir -p "$N/build/$piece"; cp "$N/sample/$piece.txt" "$N/build/$piece/dance.txt"; echo "$piece:"; (cd "$N/build/$piece" && "$ROOT/$N/build/n_checks") || bad=1; done
exit $bad
