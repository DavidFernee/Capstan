#!/bin/sh
# Builds the tall ship programs with the native Capstan compiler and runs their checks.
#   research/keel-twin/tallships/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../../.."; N=research/keel-twin; mkdir -p "$N/build"
. "$N/sources.sh"; . "$N/tallships/sources.sh"
for p in tallship_checks tallship_photo tallship_clips tallship_clear; do
    build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$p" $TALLSHIPS "$N/programs/$p.cap"; chmod 700 "$N/build/$p"
done
build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/endeavour_decks" $DECKS "$N/programs/endeavour_decks.cap"; chmod 700 "$N/build/endeavour_decks"
# Endeavour's table is what her plan's readings give.
(cd "$N/tallships" && python3 loft.py plans/endeavour.txt 2>/dev/null | cmp - endeavour_lines.cap)
"$N/build/tallship_checks"
# Nothing goes through anything: sails and spars through rigging, or anybody through the ship, her lines or each other.
for p in tallship_clips tallship_clear; do for i in 0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33; do echo "$p $i"; done; done | xargs -P4 -L1 sh -c '"$0/$1" "$2"' "$N/build"
