#!/bin/sh
# Builds Keel soccer's players with the native Capstan compiler (no C compiler, no other language) and runs what can be measured. Under a minute.
#   research/keel-athletes/soccer/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../../.."; N=research/keel-athletes; mkdir -p "$N/build"; . "$N/soccer/sources.sh"
make_() { out=$1; shift; rm -f "$N/build/soccer_$out"; "${CAPSTANC:-build/capstanc-native}" native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/soccer_$out" "$@" && chmod 700 "$N/build/soccer_$out"; }
make_ checks $BONES_ "$N/soccer/programs/checks.cap"
make_ strip $BONES_ "$N/soccer/programs/strip.cap"
make_ photo $SOCCER_PHOTO_ "$N/soccer/programs/photo.cap"
make_ figure $SOCCER_FIGURE_ "$N/soccer/programs/figure.cap"
"$N/build/soccer_checks"
