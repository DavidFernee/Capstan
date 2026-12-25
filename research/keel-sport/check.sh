#!/bin/sh
# Builds Keel sport with the native Capstan compiler (no C compiler, no other language) and runs its checks.
#   research/keel-sport/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; S=research/keel-sport; N=research/keel-twin; mkdir -p "$S/build"
. "$S/sources.sh"
make_() { out=$1; shift; rm -f "$S/build/$out"; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$S/build/$out" "$@" && chmod 700 "$S/build/$out"; }
for p in checks grass_photo player_photo motion_sheet stadium_photo venue_photo roll_photo row_photo girths survey match_photo moments; do make_ $p $SPORT "$S/programs/$p.cap"; done
"$S/build/checks"
