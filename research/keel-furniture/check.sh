#!/bin/sh
# Builds Keel's furniture with the native Capstan compiler (no C compiler, no other language), runs its checks, and requires the
# compiler to refuse each program in refused/ for the reason on its first line.
#   research/keel-furniture/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-furniture; mkdir -p "$N/build"
. "$N/sources.sh"
# What an earlier run built is removed first, so that a build that fails cannot pass on an old program.
make_() { out=$1; shift; rm -f "$N/build/$out"; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@" && chmod 700 "$N/build/$out"; }
bad=0
make_ checks $PICTURES "$N/programs/checks.cap"; "$N/build/checks" || bad=1
make_ drop_checks $FALLING "$N/programs/drop_checks.cap"; "$N/build/drop_checks" || bad=1; make_ drop $FALLING "$N/programs/drop.cap"; make_ drop_photo $FALLING "$N/programs/drop_photo.cap"
make_ mess_checks $MESS "$N/programs/mess_checks.cap"; "$N/build/mess_checks" || bad=1; make_ mess_photo $MESS "$N/programs/mess_photo.cap"
make_ hello $PICTURES "$N/programs/hello.cap"; make_ catalogue $PICTURES "$N/programs/catalogue.cap"; make_ rooms $PICTURES "$N/programs/rooms.cap"; make_ levant $PICTURES "$N/programs/levant.cap"
for f in "$N"/refused/*.cap; do
    want=$(sed -n '1s|^// REFUSED: ||p' "$f")
    if said=$(build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/refused" $PICTURES "$f" 2>&1); then echo "FAIL: accepted: $f"; bad=1
    elif printf '%s' "$said" | grep -Eq "$want"; then echo "PASS: the compiler refuses $(basename "$f" .cap | tr _ ' ')"
    else echo "FAIL: refused for another reason: $f"; printf '%s\n' "$said" | head -3; bad=1; fi
done
# Everything of Keel's that draws or moves, and this, in one program.
OURS="$PICTURES"; HERE=$N; N=research/keel-physics; . "$N/sources.sh"; drawing; THEIRS="$PICTURES $DEMOS $ABOARD"; N=$HERE
ALL=$(printf "%s\n" $THEIRS $OURS | awk "!seen[\$0]++")
if make_ together $ALL "$N/programs/together.cap" && "$N/build/together"; then echo "PASS: builds in one program with the ships, the people, the physics and the materials"; else echo "FAIL: does not build with the rest of Keel"; bad=1; fi
make_ bench $ALL "$N/programs/bench.cap"
exit $bad
