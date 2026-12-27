#!/bin/sh
# Builds and runs Keel fire's checks, then prints how much water different fires need and how it does against real fires. About seven minutes.
#   research/keel-fire/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; . research/keel-fire/sources.sh; O=$H/build; mkdir -p "$O"
make_() { p=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$O/$p" $REAL "$@" "$H/programs/$p.cap"; chmod 700 "$O/$p"; }
for p in fire_checks how_much fauna_checks real_fires; do make_ $p $FIRE; done
make_ room_tests $INSIDE $H/lib/trials.cap; make_ goods_tests $INSIDE; make_ flat_fires $INSIDE
"$O/goods_tests" > "$O/goods.txt" & goods=$!
for w in mild hot black; do "$O/fauna_checks" $w > "$O/$w.txt" & done
bad=0; "$O/fire_checks" || bad=1; "$O/fauna_checks" || bad=1; "$O/room_tests" || bad=1; "$O/flat_fires" || bad=1; "$O/how_much"; "$O/real_fires"; wait $goods || bad=1; cat "$O/goods.txt"; wait
echo "Animals caught. Published, many kinds followed through fires: 2% in mild ones, 7% in severe ones (2 to 21)."; cat "$O/mild.txt" "$O/hot.txt" "$O/black.txt"
exit $bad
