#!/bin/sh
# Builds this library's checks with the native Capstan compiler and runs them. After `make native`, from anywhere:
#   research/keel-beach/check.sh
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-beach; mkdir -p "$N/build"
. "$N/sources.sh"
build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/checks" $WATER $FIGURES "$N/lib/place.cap" "$N/lib/sea.cap" $COMPANY "$N/programs/checks.cap"
chmod 700 "$N/build/checks"
build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/photo" $PHOTO "$N/programs/photo.cap"; chmod 700 "$N/build/photo"
cd "$N/places"; ../build/checks
