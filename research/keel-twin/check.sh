#!/bin/sh
# Builds every program of the twin with the native Capstan compiler (no C compiler, no other language), runs the checks, and
# requires the compiler to refuse each program in refused/ for the reason written on its first line. This script only starts
# Capstan programs: run() does not yet start anything, so Capstan cannot do that part itself.
#   research/keel-twin/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-twin; mkdir -p "$N/build"
. "$N/sources.sh"
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
make_ checks $TRIAL "$N/programs/checks.cap"; make_ draw_checks $DRAWING "$N/programs/draw_checks.cap"; make_ fleet $SCIENCE "$N/programs/fleet_report.cap"
make_ voyage $TRIAL "$N/programs/voyage_report.cap"; make_ pictures $DRAWING "$N/programs/pictures.cap"; make_ photo $DRAWING "$N/programs/photo.cap"; make_ sheets $SHEETS "$N/programs/sheets.cap"
make_ air_checks $FLIGHT "$N/programs/air_checks.cap"; make_ air_report $FLIGHT "$N/programs/air_report.cap"; make_ air_photo $AIRCRAFT "$N/programs/air_photo.cap"
make_ land_checks $VEHICLES "$N/programs/land_checks.cap"; make_ land_photo $VEHICLES "$N/programs/land_photo.cap"
for b in build_checks town_photo walk_map build_bench; do make_ $b $TOWN "$N/programs/$b.cap"; done
make_ old_age $OLD "$N/programs/old_age.cap"; make_ roofs $OLD "$N/programs/roofs.cap"
for b in vic_checks light_checks experiments vic_photo; do make_ $b $VICTORIA "$N/programs/$b.cap"; done
for b in rail_checks rail_photo station_photo rail_register reel; do make_ $b $RAIL "$N/programs/$b.cap"; done
"$N/build/rail_checks"; "$N/build/checks"; "$N/build/draw_checks"; "$N/build/air_checks"; "$N/build/land_checks"; "$N/build/build_checks"; "$N/build/vic_checks"; "$N/build/light_checks"; "$N/build/experiments"; "$N/build/old_age"; "$N/build/roofs"
bad=0
for f in "$N"/refused/*.cap; do
    want=$(sed -n '1s|^// REFUSED: ||p' "$f")
    if said=$(build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/refused" $TRIAL "$f" 2>&1); then echo "FAIL: accepted: $f"; bad=1
    elif printf '%s' "$said" | grep -Eq "$want"; then echo "PASS: the compiler refuses $(basename "$f" .cap | tr _ ' ')"
    else echo "FAIL: refused for another reason: $f"; printf '%s\n' "$said" | head -3; bad=1; fi
done
exit $bad
