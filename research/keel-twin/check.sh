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
make_ boarding_checks $CREWS "$N/programs/boarding_checks.cap"; make_ boarding_film $DRESSED "$N/programs/boarding_film.cap"; make_ worn_report $DRESSED "$N/programs/worn_report.cap"; make_ open_photo $CREWS "$N/programs/open_photo.cap"; make_ touching_report $CREWS "$N/programs/touching_report.cap"; make_ landing_photo $CREWS "$N/programs/landing_photo.cap"
make_ road_checks $ROAD "$N/programs/road_checks.cap"; make_ road_photo $ROAD "$N/programs/road_photo.cap"; make_ road_fleet $ROAD "$N/programs/road_fleet.cap"; make_ road_report $ROAD "$N/programs/road_report.cap"
make_ drive_checks $MOVING "$N/programs/drive_checks.cap"; make_ skid_checks $MOVING "$N/programs/skid_checks.cap"; make_ road_crash_checks $MOVING "$N/programs/road_crash_checks.cap"; make_ wreck_checks $MOVING "$N/programs/wreck_checks.cap"; make_ guard_checks $MOVING "$N/programs/guard_checks.cap"; make_ seat_photo $MOVING "$N/programs/seat_photo.cap"; make_ crash_photo $MOVING "$N/programs/crash_photo.cap"; make_ drive_day $MOVING "$N/programs/drive_day.cap"; make_ drive_photo $MOVING "$N/programs/drive_photo.cap"; make_ road_film $FILMED "$N/programs/road_film.cap"
"$N/build/checks"; "$N/build/draw_checks"; "$N/build/air_checks"; "$N/build/land_checks"; "$N/build/boarding_checks"; "$N/build/road_checks"; "$N/build/drive_checks"; "$N/build/skid_checks"; "$N/build/road_crash_checks"; "$N/build/wreck_checks"; "$N/build/guard_checks"
bad=0
for f in "$N"/refused/*.cap; do
    want=$(sed -n '1s|^// REFUSED: ||p' "$f")
    if said=$(build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/refused" $TRIAL "$f" 2>&1); then echo "FAIL: accepted: $f"; bad=1
    elif printf '%s' "$said" | grep -Eq "$want"; then echo "PASS: the compiler refuses $(basename "$f" .cap | tr _ ' ')"
    else echo "FAIL: refused for another reason: $f"; printf '%s\n' "$said" | head -3; bad=1; fi
done
exit $bad
