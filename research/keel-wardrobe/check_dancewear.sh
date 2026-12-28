#!/bin/sh
# Cuts the tutu and the pointe shoes for five women and a man of quite different build, and measures how they fit.     research/keel-wardrobe/check_dancewear.sh     after `make native`, from anywhere
# Net and feathers let some of the light by, which only research/keel-swan's camera knows how to draw, so the files that make up the program are named there. About a minute.
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-swan; . "$N/sources.sh"; D=research/keel-wardrobe; t=$D/build/trimmed/dancewear; rm -rf "$t"; mkdir -p "$D/build"
from=$(python3 -I "$N/trim.py" "$t" $STAGE "$D/programs/dancewear_checks.cap"); mkdir -p "$t/lib/native"; cp lib/native/rt.cap "$t/lib/native/rt.cap"
build/capstanc-native native --strict --release --root "$t" --rt lib/native/rt.cap -o "$D/build/dancewear_checks" $from; chmod 700 "$D/build/dancewear_checks"; "$D/build/dancewear_checks"
