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
make_ hello $PICTURES "$N/programs/hello.cap"; make_ catalogue $PICTURES "$N/programs/catalogue.cap"; make_ rooms $PICTURES "$N/programs/rooms.cap"; make_ levant $PICTURES "$N/programs/levant.cap"; make_ wheel_film $PICTURES "$N/programs/wheel_film.cap"
for f in "$N"/refused/*.cap; do
    want=$(sed -n '1s|^// REFUSED: ||p' "$f")
    if said=$(build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/refused" $PICTURES "$f" 2>&1); then echo "FAIL: accepted: $f"; bad=1
    elif printf '%s' "$said" | grep -Eq "$want"; then echo "PASS: the compiler refuses $(basename "$f" .cap | tr _ ' ')"
    else echo "FAIL: refused for another reason: $f"; printf '%s\n' "$said" | head -3; bad=1; fi
done
# Everything of Keel's that draws or moves, and this. One program cannot hold it all (250,000 syntax nodes), so four do: the furniture with the ships
# and the people, the furniture with everything that draws, the furniture with the physics, and all of those without the furniture. Every two files meet in at least one of them, so a name
# used twice anywhere is still refused.
one_() { printf "%s\n" "$@" | awk "!seen[\$0]++"; }
OURS="$PICTURES"; HERE=$N; N=research/keel-physics; . "$N/sources.sh"; drawing; N=$HERE; MANNED='/(people|motion|yard|twin|navy)/'
PLAIN=$(one_ $PICTURES | grep -Ev "$MANNED"); MOVING="$DEMOS $ABOARD"
PLAIN="$PLAIN research/keel-twin/lib/yard/loft.cap"          # it stands by itself, and the airfield and the letters on aircraft are set out with it
if [ "$(one_ $PICTURES | grep -Ec "$MANNED")" -eq 0 ] || one_ $MOVING $OURS | grep -Eq "$MANNED"; then echo "FAIL: Keel's folders have moved, so the programs no longer pair every file"; bad=1; fi
meets_() { said=$1; prog=$2; shift 2; if make_ "$prog" $(one_ "$@") "$N/programs/$prog.cap" && "$N/build/$prog"; then echo "PASS: $said"; else echo "FAIL: does not build: $said"; bad=1; fi; }
# The first is for the ships and the people. Buildings and the airfield meet the furniture in the second and the people in the third, so
# here their stand-ins keep the program within the limit; so does leaving out the picture maker (path, film and clean), which meets both in the same two. Were one of them missing from the second, the check below would say so.
slim_() { one_ "$@" | sed "s|/buildings/fabric\.cap|/buildings/no_buildings.cap|;s|/land/airfield\.cap|/land/no_airfield.cap|" | grep -Ev '/render/(estate|indoors|path|film|clean)\.cap|/land/(groundplan|sward)\.cap'; }; SLIM=$(slim_ $PICTURES)
for f in $(one_ $PICTURES); do one_ $SLIM $PLAIN | grep -qx "$f" || { echo "FAIL: $f meets the furniture in none of these programs"; bad=1; }; done
meets_ "builds in one program with the ships, the people and the materials" together $SLIM $OURS
meets_ "builds in one program with everything that draws, and the materials" together_drawing $PLAIN $OURS
meets_ "builds in one program with the physics, the damaged ship and the materials" together_moving $(slim_ $PLAIN) $MOVING $OURS
meets_ "the ships, the people and the physics build in one program without the furniture" together_without $PICTURES $MOVING
make_ bench $(one_ $SLIM $OURS) "$N/programs/bench.cap"
exit $bad
