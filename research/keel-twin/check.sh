#!/bin/sh
# Builds every program of the twin with the native Capstan compiler (no C compiler, no other language), runs the checks, and
# requires the compiler to refuse each program in refused/ for the reason written on its first line. This script only starts
# Capstan programs: run() does not yet start anything, so Capstan cannot do that part itself.
#   research/keel-twin/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-twin; mkdir -p "$N/build"
. "$N/sources.sh"
. research/keel/making.sh          # made: builds a program past the compiler's limit on size without what it never uses
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
make_ checks $TRIAL "$N/programs/checks.cap"; make_ draw_checks $DRAWING "$N/programs/draw_checks.cap"; make_ fleet $SCIENCE "$N/programs/fleet_report.cap"
make_ voyage $TRIAL "$N/programs/voyage_report.cap"; make_ pictures $DRAWING "$N/programs/pictures.cap"; make_ photo $DRAWING "$N/programs/photo.cap"; make_ sheets $SHEETS "$N/programs/sheets.cap"
make_ air_checks $FLIGHT "$N/programs/air_checks.cap"; make_ air_report $FLIGHT "$N/programs/air_report.cap"; make_ air_photo $AIRCRAFT "$N/programs/air_photo.cap"
make_ horse_checks $HORSES "$N/programs/horse_checks.cap"; make_ horse_report $HORSES "$N/programs/horse_report.cap"; make_ horse_marks $HORSES "$N/programs/horse_marks.cap"; make_ horse_photo $HORSES "$N/programs/horse_photo.cap"; make_ horse_line $HORSES "$N/programs/horse_line.cap"; make_ horse_fit $HORSES "$N/programs/horse_fit.cap"; make_ horse_muster $HORSES "$N/programs/horse_muster.cap"; make_ horse_sitter $HORSES "$N/programs/horse_sitter.cap"; make_ horse_trick $HORSES "$N/programs/horse_trick.cap"; make_ horse_soft $HORSES "$N/programs/horse_soft.cap"; make_ horse_stand $HORSES "$N/programs/horse_stand.cap"; make_ horse_joints $HORSES "$N/programs/horse_joints.cap"; make_ horse_nod $HORSES "$N/programs/horse_nod.cap"
make_ burner_photo $AIRCRAFT "$N/programs/burner_photo.cap"; make_ burner_film $AIRCRAFT "$N/programs/burner_film.cap"; make_ avalon_film $AIRSHOW "$N/programs/avalon_film.cap"; make_ airshow_film $AIRSHOW "$N/programs/airshow_film.cap"; make_ avalon_photo $AIRSHOW "$N/programs/avalon_photo.cap"
make_ land_checks $VEHICLES "$N/programs/land_checks.cap"; make_ land_photo $VEHICLES "$N/programs/land_photo.cap"
(HERE__=$N; N=research/keel-athletes; . "$N/sources.sh"; N=$HERE__; made "$N/build/written_down" $(without "likeness outline tape touch three sports") "$N/people/written_down.cap"; made "$N/build/carried" $(without "likeness outline tape touch three sports") "$N/people/carried.cap")
make_ boarding_checks $CREWS "$N/programs/boarding_checks.cap"; made "$N/build/boarding_film" $DRESSED "$N/programs/boarding_film.cap"; make_ boarding_poses $CREWS "$N/programs/boarding_poses.cap"; make_ attired_checks $ATTIRED "$N/programs/attired_checks.cap"; make_ attired_photo $ATTIRED "$N/programs/attired_photo.cap"; make_ attired_report $ATTIRED "$N/programs/attired_report.cap"; made "$N/build/worn_report" $DRESSED "$N/programs/worn_report.cap"; make_ open_photo $CREWS "$N/programs/open_photo.cap"; make_ touching_report $CREWS "$N/programs/touching_report.cap"; make_ landing_photo $CREWS "$N/programs/landing_photo.cap"
make_ road_checks $ROAD "$N/programs/road_checks.cap"; make_ road_photo $ROAD "$N/programs/road_photo.cap"; make_ road_fleet $ROAD "$N/programs/road_fleet.cap"; make_ road_report $ROAD "$N/programs/road_report.cap"
made "$N/build/city_fleet_checks" $CITY_FLEET "$N/emergency/measures.cap" "$N/emergency/own_city.cap" "$N/programs/emergency_checks.cap"; made "$N/build/country_fleet_checks" $COUNTRY_FLEET "$N/emergency/measures.cap" "$N/emergency/own_country.cap" "$N/programs/emergency_checks.cap"; made "$N/build/light_fleet_checks" $LIGHT_FLEET "$N/emergency/measures.cap" "$N/emergency/own_light.cap" "$N/programs/emergency_checks.cap"
made "$N/build/city_fleet_photo" $CITY_FLEET "$N/emergency/yard.cap" "$N/programs/emergency_photo.cap"; made "$N/build/country_fleet_photo" $COUNTRY_FLEET "$N/emergency/yard.cap" "$N/programs/emergency_photo.cap"; made "$N/build/light_fleet_photo" $LIGHT_FLEET "$N/emergency/yard.cap" "$N/programs/emergency_photo.cap"
for b in kerbside_checks kerbside_find kerbside_poses kerbside_photo; do make_ $b $KERBSIDE "$N/programs/$b.cap"; done
for b in build_checks town_photo walk_map build_bench; do make_ $b $TOWN "$N/programs/$b.cap"; done
make_ old_age $OLD "$N/programs/old_age.cap"; make_ roofs $OLD "$N/programs/roofs.cap"
for b in vic_checks light_checks experiments vic_photo; do make_ $b $VICTORIA "$N/programs/$b.cap"; done
made "$N/build/working_figures" $CITY_FLEET "$N/emergency/figures.cap" "$N/programs/working_figures.cap"
for b in great_checks great_photo; do make_ $b $GREAT "$N/programs/$b.cap"; done
for b in landmark_checks landmark_photo ride_film; do make_ $b $LANDMARKS "$N/programs/$b.cap"; done
"$N/build/checks"; "$N/build/draw_checks"; "$N/build/air_checks"; "$N/build/land_checks"; "$N/build/boarding_checks"; (cd "$N/build" && ./attired_checks); "$N/build/horse_checks"; "$N/build/road_checks"; "$N/build/city_fleet_checks"; "$N/build/country_fleet_checks"; "$N/build/light_fleet_checks"; (cd "$N/build" && ./working_figures && cmp working-figures.csv ../emergency/working-figures.csv); "$N/build/kerbside_checks"; "$N/build/build_checks"; "$N/build/vic_checks"; "$N/build/great_checks"; "$N/build/landmark_checks"; "$N/build/light_checks"; "$N/build/experiments"; "$N/build/old_age"; "$N/build/roofs"
bad=0
for f in "$N"/refused/*.cap; do
    want=$(sed -n '1s|^// REFUSED: ||p' "$f")
    if said=$(build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/refused" $TRIAL "$f" 2>&1); then echo "FAIL: accepted: $f"; bad=1
    elif printf '%s' "$said" | grep -Eq "$want"; then echo "PASS: the compiler refuses $(basename "$f" .cap | tr _ ' ')"
    else echo "FAIL: refused for another reason: $f"; printf '%s\n' "$said" | head -3; bad=1; fi
done
exit $bad
