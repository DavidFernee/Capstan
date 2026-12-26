#!/bin/sh
# Builds and runs Keel fire's checks, then prints how much water different fires need and how it does against real fires. About two minutes.
#   research/keel-fire/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; . research/keel-fire/sources.sh; O=$H/build; mkdir -p "$O"
make_() { build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$O/$1" $REAL $FIRE "$H/programs/$1.cap"; chmod 700 "$O/$1"; }
for p in fire_checks how_much fauna_checks real_fires; do make_ $p; done
for w in mild hot black; do "$O/fauna_checks" $w > "$O/$w.txt" & done
bad=0; "$O/fire_checks" || bad=1; "$O/fauna_checks" || bad=1; "$O/how_much"; "$O/real_fires"; wait
echo "Animals caught. Published, many kinds followed through fires: 2% in mild ones, 7% in severe ones (2 to 21)."; cat "$O/mild.txt" "$O/hot.txt" "$O/black.txt"
exit $bad
