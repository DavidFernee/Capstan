#!/bin/sh
# Makes the five plain shoes, holds them to what they must be, writes one down and reads it back with lib/loose_shoe alone.     research/keel-wardrobe/check_shoes.sh     after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; . research/keel-wardrobe/shoes_sources.sh; D=research/keel-wardrobe; B=$D/build; mkdir -p "$B"; bad=0
# What is past the compiler's size limit is built without what it never uses.
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$B/$out" $(python3 -I research/keel-athletes/whittle.py "$B/whittled/$out" "$@"); chmod 700 "$B/$out"; }
make_ plain_shoe_checks $SHOE_STUDIO "$D/programs/plain_shoe_checks.cap"; make_ shoe $SHOE_STUDIO "$D/programs/shoe.cap"; make_ shoe_picture $SHOE_STUDIO "$D/programs/shoe_picture.cap"
make_ plain_worn $SHOES_ON "$D/programs/plain_worn.cap"                          # on a person: only that it builds, since one picture takes minutes
make_ shoe_weighed $LOOSE_SHOE "$D/programs/shoe_weighed.cap"
"$B/plain_shoe_checks" || bad=1
cd "$B"; for s in trainer leather_shoe boot sandal slipper; do ./shoe $s 266 > $s.ksh; if a=$(./shoe_weighed $s.ksh); then echo "PASS: $s read back: $a"; else echo "FAIL: $s not read back"; bad=1; fi; done
# What is not a shoe is refused.
head -c 3000 boot.ksh > half.ksh; head -c 3000 /dev/zero > none.ksh; for f in half none; do if [ "$(./shoe_weighed $f.ksh)" = "not a shoe" ]; then echo "PASS: $f refused"; else echo "FAIL: $f read"; bad=1; fi; done
if [ $bad = 0 ]; then echo "plain shoes: every check passed"; else echo "plain shoes: some checks FAILED"; exit 1; fi
