#!/bin/sh
# Builds Keel's athletes with the native Capstan compiler (no C compiler, no other language), runs what can be measured, and requires the
# compiler to refuse each program in refused/ for the reason on its first line.
#   research/keel-athletes/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; TOP=$PWD; N=research/keel-athletes; mkdir -p "$N/build"
. "$N/sources.sh"
. research/keel/making.sh; make_() { out=$1; shift; made "$N/build/$out" "$@"; }
bad=0
make_ checks $(calm $(blind $(bare $(without "viewing likeness feeling anyone oval scenes touch png")))) "$N/programs/checks.cap"; "$N/build/checks" || bad=1
make_ neck_checks $BODIES "$N/programs/neck_checks.cap"; "$N/build/neck_checks" || bad=1
make_ move_checks $(bare $(without "likeness outline tape girths touch scenes feeling anyone borne moments ready veins")) $N/lib/plain_arms.cap "$N/programs/move_checks.cap"; "$N/build/move_checks" || bad=1
make_ gait_checks $MOVING $PULLS "$N/programs/watching.cap" "$N/programs/gait_checks.cap"
make_ shuffle_checks $MOVING $SHUFFLE "$N/programs/watching.cap" "$N/programs/shuffle_checks.cap"; "$N/build/shuffle_checks" || bad=1
make_ footwork_checks $MOVING $FOOTWORK "$N/programs/watching.cap" "$N/programs/footwork_checks.cap"; "$N/build/footwork_checks" || bad=1
make_ going_checks $MOVING $FOOTWORK "$N/programs/watching.cap" "$N/programs/going_checks.cap"; "$N/build/going_checks" || bad=1
make_ stride_checks $MOVING $FOOTWORK $BRAWN $WALKED "$N/programs/watching.cap" "$N/programs/stride_checks.cap"; "$N/build/stride_checks" || bad=1
make_ rising_checks $MOVING $FOOTWORK $POSSIBLE $BRAWN $WALKED $AFOOT $PULLS $SQUATS $GROUNDED $OFF_THE_BACK $SPENT "$N/programs/watching.cap" "$N/programs/rising_checks.cap"; "$N/build/rising_checks" || bad=1
make_ drills_checks $MOVING $FOOTWORK $POSSIBLE $DRILLS "$N/programs/watching.cap" "$N/programs/drills_checks.cap"; "$N/build/drills_checks" || bad=1
make_ possible_checks $MOVING $FOOTWORK $POSSIBLE "$N/programs/watching.cap" "$N/programs/possible_checks.cap"; "$N/build/possible_checks" || bad=1
make_ glade_checks $BODIES "$N/programs/glade_checks.cap"; "$N/build/glade_checks" || bad=1
make_ worn_checks $PEOPLE "$N/programs/worn_checks.cap"; for k in 0 1 2 3 4 5; do "$N/build/worn_checks" $k || bad=1; done
make_ door_checks $SKILLED $FOOTWORK $POSSIBLE $DRILLS $BRAWN $WALKED $PULLS $SQUATS $GROUNDED $OFF_THE_BACK $SPENT research/keel/doors/athletes.cap research/keel/doors/strides.cap "$N/programs/watching.cap" "$N/programs/seen_at_the_door.cap" "$N/programs/door_checks.cap"; "$N/build/door_checks" || bad=1
make_ by_themselves_checks $SKILLED $FOOTWORK $POSSIBLE $DRILLS $BRAWN $WALKED $PULLS $SQUATS $GROUNDED $OFF_THE_BACK $SPENT research/keel/doors/athletes.cap research/keel/doors/strides.cap "$N/programs/watching.cap" "$N/programs/seen_at_the_door.cap" "$N/programs/by_themselves_checks.cap"; "$N/build/by_themselves_checks" || bad=1
make_ lift_checks $SKILLED $PULLS $FOOTWORK $BRAWN $POSSIBLE $LIFTING "$N/lifting/who.cap" "$N/programs/watching.cap" "$N/lifting/programs/lift_checks.cap"; for k in 0 1 2 3 4 5 6 7 8; do "$N/build/lift_checks" $k || bad=1; done
make_ lift_plan $SKILLED $PULLS $FOOTWORK $BRAWN $LIFTING "$N/lifting/who.cap" "$N/lifting/programs/lift_plan.cap"; "$N/build/lift_plan" 8 1000 >/dev/null || bad=1
make_ workout $(calm $(boatless $(without "outline scenes likeness crowd feeling tape girths ready touch three sports gait holding suit swim_cap whiskers"))) "$N/lib/no_swimmers.cap" $PULLS "$N/lifting/named.cap" "$N/lifting/gym.cap" "$N/lifting/programs/workout.cap"      # built, not run: it takes minutes to make a person
make_ floor_checks $MOVING $PULLS $FOOTWORK $SQUATS $PILATES "$N/programs/watching.cap" "$N/floor/programs/floor_checks.cap"; "$N/build/floor_checks" || bad=1
make_ floor_look lib/shroud/png.cap $MOVING $EASEL $PULLS $FOOTWORK $SQUATS $PILATES "$N/floor/programs/floor_look.cap"
( . "$N/floor/sources.sh"; make_ mat $MAT "$N/floor/programs/mat.cap"; make_ hang_look $MAT "$N/floor/programs/hang_look.cap" ) || bad=1
make_ doable_checks $MOVING $FOOTWORK $POSSIBLE "$N/programs/watching.cap" "$N/programs/doable_checks.cap"; "$N/build/doable_checks" || bad=1
make_ afoot_checks $MOVING $FOOTWORK $BRAWN $WALKED $AFOOT $POSSIBLE "$N/programs/watching.cap" "$N/programs/afoot_checks.cap"; for part in 0 1 2 3; do "$N/build/afoot_checks" $part || bad=1; done
make_ gesture_checks $MOVING $FOOTWORK $GESTURES "$N/programs/watching.cap" "$N/programs/gesture_checks.cap"; for part in 0 1 2 3; do "$N/build/gesture_checks" $part || bad=1; done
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
make_ swim_checks $SKILLED $POSSIBLE $SWIMMING "$N/swimming/programs/swim_checks.cap"
swimmers=""; for i in 0 1 2 3 4 5 6 7 8 9; do "$N/build/swim_checks" $i > "$N/build/swim_$i.txt" & swimmers="$swimmers $!"; done
for i in $swimmers; do wait "$i" || bad=1; done; cat "$N"/build/swim_[0-9].txt
make_ swim_trial $SKILLED $SWIMMING "$N/swimming/programs/trial.cap"
make_ swims $SWIMMERS "$N/swimming/lib/pool.cap" "$N/swimming/programs/swims.cap"
# What the page in swimming/web is made with: nobody is drawn, so one has no hair and neither has grass.
make_ page_clips $(hairless "touch feeling crowd gait outline three sports likeness tape scenes plays moments girths ready anyone oval") "$N/lib/no_grass.cap" $POSSIBLE "$N/training/frame.cap" "$N/training/able.cap" $SWIMMING "$N/lib/sender.cap" "$N/swimming/lib/told.cap" "$N/swimming/programs/page_clips.cap"
make_ page_skin $(boatless $(without "touch feeling crowd gait outline three sports likeness tape scenes plays oval moments girths ready holding")) "$N/lib/no_grass.cap" "$N/training/frame.cap" "$N/training/able.cap" $(printf '%s\n' $STROKES | grep -v "splash\|wake\|swum") "$N/swimming/lib/dressed.cap" "$N/lib/sender.cap" "$N/lib/skins.cap" "$N/swimming/programs/page_skin.cap"
# In the sea of research/keel-beach.
SEA=$(N=research/keel-beach; . "$N/sources.sh"; echo $SEA) ; OPEN="$SEA $N/swimming/lib/shore.cap $N/swimming/lib/open_water.cap"
make_ sea_checks $SKILLED $POSSIBLE $SWIMMING $OPEN "$N/swimming/programs/sea_checks.cap"; (cd research/keel-beach/places; "$TOP/$N/build/sea_checks") || bad=1
make_ sea_trial $SKILLED $POSSIBLE $SWIMMING $OPEN "$N/swimming/programs/sea_trial.cap"
make_ heard $SKILLED $POSSIBLE $SWIMMING $OPEN "$N/swimming/programs/heard.cap"
make_ page_sea $(hairless "touch feeling crowd gait outline three sports likeness tape scenes plays moments girths ready anyone oval") "$N/lib/no_grass.cap" $POSSIBLE "$N/training/frame.cap" "$N/training/able.cap" $SWIMMING "$N/lib/sender.cap" "$N/swimming/lib/told.cap" $OPEN "$N/swimming/programs/page_sea.cap"
make_ page_land $SEA lib/shroud/geom.cap lib/shroud/path.cap lib/shroud/raster.cap lib/shroud/color.cap lib/shroud/png.cap "$N/swimming/lib/shore.cap" "$N/swimming/programs/page_land.cap"
make_ holding_checks $MOVING "$N/holding/programs/holding_checks.cap"; "$N/build/holding_checks" || bad=1
make_ body_checks $DRESSED "$N/programs/body_checks.cap"; "$N/build/body_checks" || bad=1
make_ vein_checks $DRESSED "$N/programs/vein_checks.cap"; "$N/build/vein_checks" || bad=1
make_ wrist_checks $DRESSED "$N/programs/wrist_checks.cap"; "$N/build/wrist_checks" || bad=1
make_ shape_checks $BODIES "$N/lib/touch.cap" "$N/programs/shape_checks.cap"; "$N/build/shape_checks" || bad=1
make_ hand_carried $(bare $(without "likeness feeling anyone outline tape girths scenes viewing oval crowd ready three sports gait veins")) $N/lib/plain_arms.cap "$N/programs/hand_carried.cap"; "$N/build/hand_carried" || bad=1
make_ borne_checks $(bare $(without "likeness feeling anyone outline tape girths scenes viewing oval crowd ready three sports gait veins")) $N/lib/plain_arms.cap "$N/programs/borne_checks.cap"; "$N/build/borne_checks" || bad=1
make_ shorts_checks $(hairless "likeness anyone outline tape girths viewing scenes touch feeling crowd oval png") "$N/programs/shorts_checks.cap"; "$N/build/shorts_checks" || bad=1
make_ bra_checks $BODIES "$N/programs/bra_checks.cap"; "$N/build/bra_checks" || bad=1
make_ fat_checks $BODIES "$N/programs/fat_checks.cap"; "$N/build/fat_checks" || bad=1
make_ cloth_checks $(ruled $(blind $(bare $(without "likeness anyone outline tape girths viewing scenes touch feeling crowd oval gait holding ready three sports")))) "$N/programs/cloth_checks.cap"
"$N/build/cloth_checks" man > "$N/build/cloth_man.txt" & man=$!
"$N/build/cloth_checks" woman > "$N/build/cloth_woman.txt" & woman=$!
"$N/build/cloth_checks" broad > "$N/build/cloth_broad.txt" & broad=$!
"$N/build/cloth_checks" skirt > "$N/build/cloth_skirt.txt" & skirt=$!
"$N/build/cloth_checks" rules || bad=1
wait $man || bad=1; wait $woman || bad=1; wait $broad || bad=1; wait $skirt || bad=1; cat "$N/build/cloth_man.txt" "$N/build/cloth_woman.txt" "$N/build/cloth_broad.txt" "$N/build/cloth_skirt.txt"
make_ swell_checks $(bare $(without "likeness anyone outline tape girths viewing scenes touch feeling crowd oval png gait holding ready three sports")) "$N/programs/swell_checks.cap"; "$N/build/swell_checks" || bad=1
make_ layered_checks $(bare $(without "likeness anyone outline tape girths viewing scenes touch feeling crowd oval png gait holding ready three sports")) "$N/lib/layered.cap" "$N/programs/layered_checks.cap"; "$N/build/layered_checks" || bad=1
make_ layer_checks $BODIES $LAYERS "$N/programs/layer_checks.cap"; for i in 0 1 2 3 4; do "$N/build/layer_checks" $i > "$N/build/layer_$i.txt" || bad=1; cat "$N/build/layer_$i.txt"; done
make_ brawn_checks $SKILLED $BRAWN "$N/programs/brawn_checks.cap"; "$N/build/brawn_checks" || bad=1
make_ bysport_checks $BODIES $BYSPORT "$N/programs/bysport_checks.cap"; "$N/build/bysport_checks" || bad=1
make_ breath_checks $DRESSED "$N/programs/breath_checks.cap"; "$N/build/breath_checks" || bad=1
make_ build_checks $(bare $BODIES) "$N/programs/build_checks.cap"; "$N/build/build_checks" || bad=1
make_ lung_checks $AIR "$N/programs/lung_checks.cap"; "$N/build/lung_checks" || bad=1
make_ carried $(leaving "suit swim_cap" $DRESSED) "$N/lib/no_swimmers.cap" "$N/programs/carried.cap"
make_ borne_fit $(bare $(without "likeness feeling anyone outline tape girths scenes viewing oval crowd ready three sports gait veins")) $N/lib/plain_arms.cap "$N/programs/borne_fit.cap"
make_ minding $BODIES $EASEL "$N/programs/minding.cap"
make_ chins $BODIES $EASEL "$N/programs/chins.cap"
make_ sheet $(calm $DRESSED) $BYSPORT $EASEL "$N/programs/sheet.cap"
make_ peeled $PEELED "$N/programs/peeled.cap"
make_ layered $(bare $(without "touch feeling crowd gait outline holding ready three sports scenes moments veins likeness")) $N/lib/plain_arms.cap $BYSPORT $LAYERS "$N/programs/layered.cap"
make_ jog $BODIES $EASEL "$N/programs/jog.cap"
make_ turns $BODIES "$N/programs/turns.cap"
make_ glance $DRESSED "$N/programs/glance.cap"
make_ faces $BODIES "$N/lib/scalp.cap" "$N/programs/faces.cap"
make_ crowd $BODIES "$N/programs/crowd.cap"
make_ survey $PEOPLE "$N/programs/survey.cap"; "$N/build/survey" 0 16 || bad=1
make_ people $DRESSED "$N/programs/people.cap"
make_ play $DRESSED "$N/programs/play.cap"
if tail -n +2 "$N/lib/points.cap" | grep -vxFf research/keel-k7/lib/core/mesh.cap; then echo "FAIL: lib/points.cap has the lines above, which research/keel-k7/lib/core/mesh.cap has not"; bad=1; fi
make_ match $MATCHES "$N/programs/match.cap"
make_ figure $(leaving "bundle moments sent apart" $MOVER_) $N/lib/carry.cap $N/lib/oval.cap "$N/football/match/figure.cap"
make_ mover $MOVER_ "$N/football/match/mover.cap"
make_ write_fan $(leaving "scenes sports three ready moments cloth_moving veins" $LEAN_) $N/lib/plain_arms.cap $CROWD "$N/crowd/programs/write.cap"
make_ look_fan $(leaving "scenes sports three ready moments cloth_moving veins" $LEAN_) $N/lib/plain_arms.cap $CROWD "$N/crowd/programs/look.cap"
make_ crowd_checks $(leaving "scenes sports three ready moments cloth_moving veins" $LEAN_) $N/lib/plain_arms.cap $CROWD $N/lib/tape.cap "$N/crowd/programs/checks.cap"; "$N/build/crowd_checks" || bad=1
make_ side_checks $(leaving apart $MOVER_) "$N/football/match/checks.cap"; "$N/build/side_checks" || bad=1
# Two in contact, skin against skin: a tackle from the side, and a ruck contest.
make_ contact_checks $MOVER_ "$N/football/match/contact_checks.cap"; for k in 1 3; do ( cd "$N/football/takes"; ../../build/contact_checks $k ) || bad=1; done
# A whole match: the score, the running and the temperaments, about a minute through C and several in the native compiler's program.
make_ whole_match $ACTS_ "$N/football/game/match.cap"
make_ cast $ACTS_ "$N/football/game/cast.cap"; ( cd "$N/football/takes"; ../../build/cast 8 1044700 100 97 && ../../build/cast 8 1197200 60 97 && ../../build/cast 8 1044700 100 96 && ../../build/cast 8 1197200 60 96 ) || bad=1
# The training drills (football/training): 900000 and a drill's number in place of a match. What is still wrong with them is listed in its README.
( cd "$N/football/takes"; for k in 1 2 3 4 5 6 7 8 9 10 11 12 13; do ../../build/cast $((900000+k)) 1000 180 96 || exit 1; done ) || bad=1
make_ timed $ACTS_ "$N/football/training/timed.cap"; for k in 1 2 4; do ( cd "$N/football/takes"; ../../build/timed $k ) || bad=1; done
make_ whistles $WHISTLES_ "$N/football/game/whistles.cap"
make_ dressed $DRESSED_ "$N/football/game/dressed.cap"
make_ parted $MOVER_ "$N/football/game/acted.cap" "$N/football/game/parted.cap"
make_ game_checks $ACTS_ "$N/football/game/checks.cap"; ( cd "$N/football/takes"; ../../build/game_checks ) || bad=1
for f in "$N"/refused/*.cap "$N"/training/refused/*.cap; do
    want=$(sed -n '1s|^// REFUSED: ||p' "$f")
    if said=$(build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/refused" $SKILLED $POSSIBLE "$f" 2>&1); then echo "FAIL: accepted: $f"; bad=1
    elif printf '%s' "$said" | grep -Eq "$want"; then echo "PASS: the compiler refuses to $(basename "$f" .cap | tr _ ' ')"
    else echo "FAIL: refused for another reason: $f"; printf '%s\n' "$said" | head -3; bad=1; fi
done
exit $bad
