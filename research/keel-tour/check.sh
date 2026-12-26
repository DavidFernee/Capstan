#!/bin/sh
# Builds Keel tour with the native Capstan compiler (no C compiler, no other language) and runs its checks, which need no download.
#   research/keel-tour/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; . research/keel-tour/sources.sh; mkdir -p "$R/build/native"
make_() { out=$1; shift; rm -f "$R/build/native/$out"; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$R/build/native/$out" "$@" && chmod 700 "$R/build/native/$out"; }
for p in checks race_told land_photo; do make_ $p $TOUR $SENDING "$R/programs/$p.cap"; done
for p in tour_photo tour_shot tour_film tour_weigh tour_crowd; do make_ $p $STAGE $SENDING "$R/programs/$p.cap"; done
"$R/build/native/checks"
