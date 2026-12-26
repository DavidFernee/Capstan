#!/bin/sh
# Builds Keel's athletes with the native Capstan compiler (no C compiler, no other language), runs what can be measured, and requires the
# compiler to refuse each program in refused/ for the reason on its first line.
#   research/keel-athletes/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-athletes; mkdir -p "$N/build"
. "$N/sources.sh"
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
bad=0
make_ checks $PHOTO "$N/programs/checks.cap"; "$N/build/checks" || bad=1
make_ neck_checks $PHOTO "$N/programs/neck_checks.cap"; "$N/build/neck_checks" || bad=1
make_ move_checks $PHOTO "$N/programs/move_checks.cap"; "$N/build/move_checks" || bad=1
make_ body_checks $PHOTO "$N/programs/body_checks.cap"; "$N/build/body_checks" || bad=1
make_ borne_checks $PHOTO "$N/programs/borne_checks.cap"; "$N/build/borne_checks" || bad=1
make_ fat_checks $PHOTO "$N/programs/fat_checks.cap"; "$N/build/fat_checks" || bad=1
make_ build_checks $PHOTO "$N/programs/build_checks.cap"; "$N/build/build_checks" || bad=1
make_ swell_checks $PHOTO "$N/programs/swell_checks.cap"; "$N/build/swell_checks" || bad=1
make_ breath_checks $PHOTO "$N/programs/breath_checks.cap"; "$N/build/breath_checks" || bad=1
make_ lung_checks $AIR "$N/programs/lung_checks.cap"; "$N/build/lung_checks" || bad=1
make_ carried $PHOTO "$N/programs/carried.cap"
make_ borne_fit $PHOTO "$N/programs/borne_fit.cap"
make_ minding $PHOTO $EASEL "$N/programs/minding.cap"
make_ chins $PHOTO $EASEL "$N/programs/chins.cap"
make_ sheet $PHOTO $EASEL "$N/programs/sheet.cap"
make_ jog $PHOTO $EASEL "$N/programs/jog.cap"
make_ turns $PHOTO "$N/programs/turns.cap"
make_ glance $PHOTO "$N/programs/glance.cap"
make_ faces $PHOTO "$N/programs/faces.cap"
make_ crowd $PHOTO "$N/programs/crowd.cap"
make_ people $PHOTO "$N/programs/people.cap"
make_ play $PHOTO "$N/programs/play.cap"
make_ match $MATCHES "$N/programs/match.cap"
for f in "$N"/refused/*.cap; do
    want=$(sed -n '1s|^// REFUSED: ||p' "$f")
    if said=$(build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/refused" $PHOTO "$f" 2>&1); then echo "FAIL: accepted: $f"; bad=1
    elif printf '%s' "$said" | grep -Eq "$want"; then echo "PASS: the compiler refuses to $(basename "$f" .cap | tr _ ' ')"
    else echo "FAIL: refused for another reason: $f"; printf '%s\n' "$said" | head -3; bad=1; fi
done
exit $bad
