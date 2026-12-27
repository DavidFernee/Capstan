#!/bin/sh
# Builds Keel's athletes with the native Capstan compiler (no C compiler, no other language), runs what can be measured, and requires the
# compiler to refuse each program in refused/ for the reason on its first line.
#   research/keel-athletes/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-athletes; mkdir -p "$N/build"
. "$N/sources.sh"
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
bad=0
make_ checks $(blind $(bare $(without "viewing likeness feeling anyone oval scenes touch png gait holding ready three sports"))) "$N/programs/checks.cap"; "$N/build/checks" || bad=1
make_ neck_checks $BODIES "$N/programs/neck_checks.cap"; "$N/build/neck_checks" || bad=1
make_ move_checks $(bare $(without "likeness outline tape girths touch scenes feeling anyone borne moments ready veins")) $N/lib/plain_arms.cap "$N/programs/move_checks.cap"; "$N/build/move_checks" || bad=1
make_ gait_checks $MOVING $PULLS "$N/programs/watching.cap" "$N/programs/gait_checks.cap"
make_ shuffle_checks $MOVING $SHUFFLE "$N/programs/watching.cap" "$N/programs/shuffle_checks.cap"; "$N/build/shuffle_checks" || bad=1
make_ footwork_checks $MOVING $FOOTWORK "$N/programs/watching.cap" "$N/programs/footwork_checks.cap"; "$N/build/footwork_checks" || bad=1
make_ going_checks $MOVING $FOOTWORK "$N/programs/watching.cap" "$N/programs/going_checks.cap"; "$N/build/going_checks" || bad=1
make_ stride_checks $MOVING $FOOTWORK $BRAWN $WALKED "$N/programs/watching.cap" "$N/programs/stride_checks.cap"; "$N/build/stride_checks" || bad=1
make_ drills_checks $MOVING $FOOTWORK $POSSIBLE $DRILLS "$N/programs/watching.cap" "$N/programs/drills_checks.cap"; "$N/build/drills_checks" || bad=1
make_ possible_checks $MOVING $FOOTWORK $POSSIBLE "$N/programs/watching.cap" "$N/programs/possible_checks.cap"; "$N/build/possible_checks" || bad=1
make_ door_checks $SKILLED $FOOTWORK $POSSIBLE $DRILLS $BRAWN $WALKED research/keel/doors/athletes.cap research/keel/doors/strides.cap "$N/programs/watching.cap" "$N/programs/door_checks.cap"; "$N/build/door_checks" || bad=1
make_ lift_checks $SKILLED $PULLS $FOOTWORK $BRAWN $POSSIBLE $LIFTING "$N/lifting/who.cap" "$N/programs/watching.cap" "$N/lifting/programs/lift_checks.cap"; for k in 0 1 2 3 4 5 6 7 8; do "$N/build/lift_checks" $k || bad=1; done
make_ lift_plan $SKILLED $PULLS $FOOTWORK $BRAWN $LIFTING "$N/lifting/who.cap" "$N/lifting/programs/lift_plan.cap"; "$N/build/lift_plan" 8 1000 >/dev/null || bad=1
make_ doable_checks $MOVING $FOOTWORK $POSSIBLE "$N/programs/watching.cap" "$N/programs/doable_checks.cap"; "$N/build/doable_checks" || bad=1
make_ limits_checks $MOVING $FOOTWORK "$N/programs/watching.cap" "$N/programs/limits_checks.cap"; "$N/build/limits_checks" || bad=1
make_ recording_checks $MOVING $RECORDED "$N/programs/watching.cap" "$N/programs/recording_checks.cap"; "$N/build/recording_checks" || bad=1
make_ kept_recording $MOVING $RECORDED "$N/programs/kept_recording.cap"
make_ sport_checks $MOVING "$N/programs/watching.cap" "$N/programs/sport_checks.cap"
"$N/build/sport_checks" > "$N/build/sport_checks.txt" & sports=$!
"$N/build/gait_checks" || bad=1
wait $sports || bad=1; cat "$N/build/sport_checks.txt"
make_ ability_checks $SKILLED "$N/training/programs/ability_checks.cap"
make_ breathing_checks $SKILLED "$N/training/programs/breathing_checks.cap"
make_ doing_checks $SKILLED "$N/training/programs/doing_checks.cap"
"$N/build/doing_checks" 0 > "$N/build/doing_0.txt" & half=$!
"$N/build/ability_checks" || bad=1
"$N/build/breathing_checks" || bad=1
"$N/build/doing_checks" 1 || bad=1
wait $half || bad=1; cat "$N/build/doing_0.txt"
make_ squad_checks $(hairless "viewing outline scenes anyone likeness crowd feeling oval touch borne") $TRAINING "$N/training/programs/squad_checks.cap"; "$N/build/squad_checks" || bad=1
make_ holding_checks $MOVING "$N/holding/programs/holding_checks.cap"; "$N/build/holding_checks" || bad=1
make_ body_checks $DRESSED "$N/programs/body_checks.cap"; "$N/build/body_checks" || bad=1
make_ vein_checks $DRESSED "$N/programs/vein_checks.cap"; "$N/build/vein_checks" || bad=1
make_ wrist_checks $DRESSED "$N/programs/wrist_checks.cap"; "$N/build/wrist_checks" || bad=1
make_ shape_checks $BODIES "$N/lib/touch.cap" "$N/programs/shape_checks.cap"; "$N/build/shape_checks" || bad=1
make_ borne_checks $(bare $(without "likeness feeling anyone outline tape girths scenes viewing oval crowd ready three sports gait veins")) $N/lib/plain_arms.cap "$N/programs/borne_checks.cap"; "$N/build/borne_checks" || bad=1
make_ shorts_checks $(hairless "likeness anyone outline tape girths viewing scenes touch feeling crowd oval png") "$N/programs/shorts_checks.cap"; "$N/build/shorts_checks" || bad=1
make_ fat_checks $BODIES "$N/programs/fat_checks.cap"; "$N/build/fat_checks" || bad=1
make_ swell_checks $(bare $(without "likeness anyone outline tape girths viewing scenes touch feeling crowd oval png gait holding ready three sports")) "$N/programs/swell_checks.cap"; "$N/build/swell_checks" || bad=1
make_ layer_checks $BODIES $LAYERS "$N/programs/layer_checks.cap"; for i in 0 1 2 3 4; do "$N/build/layer_checks" $i > "$N/build/layer_$i.txt" || bad=1; cat "$N/build/layer_$i.txt"; done
make_ brawn_checks $SKILLED $BRAWN "$N/programs/brawn_checks.cap"; "$N/build/brawn_checks" || bad=1
make_ bysport_checks $BODIES $BYSPORT "$N/programs/bysport_checks.cap"; "$N/build/bysport_checks" || bad=1
make_ breath_checks $DRESSED "$N/programs/breath_checks.cap"; "$N/build/breath_checks" || bad=1
make_ build_checks $(bare $BODIES) "$N/programs/build_checks.cap"; "$N/build/build_checks" || bad=1
make_ lung_checks $AIR "$N/programs/lung_checks.cap"; "$N/build/lung_checks" || bad=1
make_ carried $DRESSED "$N/programs/carried.cap"
make_ borne_fit $(bare $(without "likeness feeling anyone outline tape girths scenes viewing oval crowd ready three sports gait veins")) $N/lib/plain_arms.cap "$N/programs/borne_fit.cap"
make_ minding $BODIES $EASEL "$N/programs/minding.cap"
make_ chins $BODIES $EASEL "$N/programs/chins.cap"
make_ sheet $DRESSED $BYSPORT $EASEL "$N/programs/sheet.cap"
make_ peeled $PEELED "$N/programs/peeled.cap"
make_ layered $(bare $(without "touch feeling crowd gait outline holding ready three sports scenes moments veins likeness")) $N/lib/plain_arms.cap $BYSPORT $LAYERS "$N/programs/layered.cap"
make_ jog $BODIES $EASEL "$N/programs/jog.cap"
make_ turns $BODIES "$N/programs/turns.cap"
make_ glance $DRESSED "$N/programs/glance.cap"
make_ faces $BODIES "$N/lib/scalp.cap" "$N/programs/faces.cap"
make_ crowd $BODIES "$N/programs/crowd.cap"
make_ people $DRESSED "$N/programs/people.cap"
make_ play $DRESSED "$N/programs/play.cap"
if tail -n +2 "$N/lib/points.cap" | grep -vxFf research/keel-k7/lib/core/mesh.cap; then echo "FAIL: lib/points.cap has the lines above, which research/keel-k7/lib/core/mesh.cap has not"; bad=1; fi
make_ match $MATCHES "$N/programs/match.cap"
for f in "$N"/refused/*.cap "$N"/training/refused/*.cap; do
    want=$(sed -n '1s|^// REFUSED: ||p' "$f")
    if said=$(build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/refused" $SKILLED $POSSIBLE "$f" 2>&1); then echo "FAIL: accepted: $f"; bad=1
    elif printf '%s' "$said" | grep -Eq "$want"; then echo "PASS: the compiler refuses to $(basename "$f" .cap | tr _ ' ')"
    else echo "FAIL: refused for another reason: $f"; printf '%s\n' "$said" | head -3; bad=1; fi
done
exit $bad
