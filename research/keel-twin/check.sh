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
make_ horse_checks $HORSES "$N/programs/horse_checks.cap"; make_ gallop_checks $HORSES "$N/programs/gallop_checks.cap"; make_ hair_checks $HORSES "$N/programs/hair_checks.cap"; make_ rear_checks $HORSES "$N/programs/rear_checks.cap"; make_ horse_carry $HORSES "$N/programs/horse_carry.cap"; make_ horse_outline $HORSES "$N/programs/horse_outline.cap"; make_ horse_report $HORSES "$N/programs/horse_report.cap"; make_ horse_marks $HORSES "$N/programs/horse_marks.cap"; make_ horse_photo $HORSES "$N/programs/horse_photo.cap"; make_ horse_line $HORSES "$N/programs/horse_line.cap"; make_ horse_fit $HORSES "$N/programs/horse_fit.cap"; make_ horse_muster $HORSES "$N/programs/horse_muster.cap"; make_ horse_sitter $HORSES "$N/programs/horse_sitter.cap"; make_ horse_trick $HORSES "$N/programs/horse_trick.cap"; make_ horse_soft $HORSES "$N/programs/horse_soft.cap"; make_ horse_stand $HORSES "$N/programs/horse_stand.cap"; make_ horse_joints $HORSES "$N/programs/horse_joints.cap"; make_ horse_nod $HORSES "$N/programs/horse_nod.cap"; make_ horse_alive $HORSES "$N/programs/horse_alive.cap"; make_ horse_day $HORSES "$N/programs/horse_day.cap"; make_ horse_herd $HORSES "$N/programs/horse_herd.cap"; make_ dung_photo $HORSES "$N/programs/dung_photo.cap"; make_ horse_bolt $HORSES "$N/programs/horse_bolt.cap"; make_ horse_stampede $HORSES "$N/programs/horse_stampede.cap"; make_ horse_charge $HORSES "$N/programs/horse_charge.cap"; make_ horse_jump $HORSES "$N/programs/horse_jump.cap"; make_ horse_trench $HORSES "$N/programs/horse_trench.cap"; make_ horse_lines $HORSES "$N/programs/horse_lines.cap"; make_ run_checks $HORSES "$N/programs/run_checks.cap"; make_ life_checks $HORSES "$N/programs/life_checks.cap" make_ horse_tail $HORSES "$N/programs/horse_tail.cap";
make_ hoof_checks $HOOFS "$N/programs/hoof_checks.cap"; make_ tread_checks $TREAD "$N/programs/tread_checks.cap"; make_ hoofbeats $HOOFS "$N/programs/hoofbeats.cap"
for p in checks photo march report day joints corps; do make_ "camel_$p" $CAMELS "$N/programs/camel_$p.cap"; done
for b in build_checks town_photo walk_map build_bench; do make_ $b $TOWN "$N/programs/$b.cap"; done
make_ old_age $OLD "$N/programs/old_age.cap"
for b in vic_checks light_checks experiments vic_photo; do make_ $b $VICTORIA "$N/programs/$b.cap"; done
"$N/build/checks"; "$N/build/draw_checks"; "$N/build/air_checks"; "$N/build/land_checks"; "$N/build/horse_checks"; "$N/build/gallop_checks"; "$N/build/hair_checks"; "$N/build/rear_checks"; "$N/build/life_checks"; "$N/build/run_checks"; "$N/build/hoof_checks"; "$N/build/tread_checks"; "$N/build/build_checks"; "$N/build/vic_checks"; "$N/build/light_checks"; "$N/build/experiments"; "$N/build/old_age"
"$N/build/camel_checks"
bad=0
for f in "$N"/refused/*.cap; do
    want=$(sed -n '1s|^// REFUSED: ||p' "$f")
    if said=$(build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/refused" $TRIAL "$f" 2>&1); then echo "FAIL: accepted: $f"; bad=1
    elif printf '%s' "$said" | grep -Eq "$want"; then echo "PASS: the compiler refuses $(basename "$f" .cap | tr _ ' ')"
    else echo "FAIL: refused for another reason: $f"; printf '%s\n' "$said" | head -3; bad=1; fi
done
exit $bad
