#!/bin/sh
# Builds and runs Keel fire's checks, then prints how much water different fires need. About ten seconds.
#   research/keel-fire/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; . research/keel-fire/sources.sh; O=$H/build; mkdir -p "$O"
make_() { build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$O/$1" $REAL $FIRE "$H/programs/$1.cap"; chmod 700 "$O/$1"; }
make_ fire_checks; make_ how_much
bad=0; "$O/fire_checks" || bad=1; "$O/how_much"
exit $bad
