#!/bin/sh
# Builds Keel's ball skills with the native Capstan compiler (no C compiler, no other language) and runs what can be measured, four at a time.
#   research/keel-ball/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-ball; mkdir -p "$N/build"
. "$N/sources.sh"
make_() { out=$1; shift; "${CAPSTANC:-build/capstanc-native}" native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
make_ checks $HELD "$N/programs/checks.cap"
make_ skill $HELD "$N/programs/skill.cap"
for p in balls basketball football cricket; do { if "$N/build/checks" $p >"$N/build/$p.txt" 2>&1; then echo 0; else echo 1; fi >"$N/build/$p.ended"; } & done; wait
bad=0
for p in balls basketball football cricket; do cat "$N/build/$p.txt"; [ "$(cat "$N/build/$p.ended")" = 0 ] || bad=1; done
exit $bad
