#!/bin/sh
# Builds Keel's athletes with the native Capstan compiler (no C compiler, no other language), runs what can be measured, and requires the
# compiler to refuse each program in refused/ for the reason on its first line.
#   research/keel-athletes/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-athletes; mkdir -p "$N/build"
. "$N/sources.sh"
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
bad=0
make_ checks $(bare $(without "likeness feeling anyone oval scenes touch")) "$N/programs/checks.cap"; "$N/build/checks" || bad=1
make_ neck_checks $(bare $(without "likeness feeling anyone tape outline oval scenes png touch")) "$N/programs/neck_checks.cap"; "$N/build/neck_checks" || bad=1
make_ move_checks $(bare $(without "likeness anyone outline tape touch feeling")) "$N/programs/move_checks.cap"; "$N/build/move_checks" || bad=1
make_ gait_checks $(bare $(without "likeness feeling anyone tape outline oval scenes png")) $PULLS "$N/programs/watching.cap" "$N/programs/gait_checks.cap"; "$N/build/gait_checks" || bad=1
make_ shuffle_checks $(bare $(without "likeness feeling anyone tape outline oval scenes png")) $SHUFFLE "$N/programs/watching.cap" "$N/programs/shuffle_checks.cap"; "$N/build/shuffle_checks" || bad=1
make_ sport_checks $(bare $(without "likeness feeling anyone tape outline oval scenes png")) "$N/programs/watching.cap" "$N/programs/sport_checks.cap"; "$N/build/sport_checks" || bad=1
make_ ability_checks $TRAINED "$N/training/programs/ability_checks.cap"
make_ breathing_checks $TRAINED "$N/training/programs/breathing_checks.cap"
make_ doing_checks $TRAINED "$N/training/programs/doing_checks.cap"
"$N/build/doing_checks" 0 > "$N/build/doing_0.txt" & half=$!
"$N/build/ability_checks" || bad=1
"$N/build/breathing_checks" || bad=1
"$N/build/doing_checks" 1 || bad=1
wait $half || bad=1; cat "$N/build/doing_0.txt"
make_ holding_checks $(bare $(without "likeness anyone outline tape touch feeling")) "$N/holding/programs/holding_checks.cap"; "$N/build/holding_checks" || bad=1
make_ body_checks $(bare $(without "likeness feeling outline tape touch png")) "$N/programs/body_checks.cap"; "$N/build/body_checks" || bad=1
make_ shape_checks $(bare $(without "likeness anyone outline scenes feeling")) "$N/programs/shape_checks.cap"; "$N/build/shape_checks" || bad=1
make_ borne_checks $(bare $(without "likeness feeling anyone tape outline oval scenes")) "$N/programs/borne_checks.cap"; "$N/build/borne_checks" || bad=1
make_ fat_checks $(bare $(without "likeness feeling anyone outline oval scenes touch")) "$N/programs/fat_checks.cap"; "$N/build/fat_checks" || bad=1
make_ swell_checks $(bare $(without "likeness feeling anyone outline oval scenes touch")) "$N/programs/swell_checks.cap"; "$N/build/swell_checks" || bad=1
make_ carried $(bare $(without "likeness feeling outline tape")) "$N/programs/carried.cap"
make_ borne_fit $(bare $(without "likeness feeling anyone tape outline oval scenes")) "$N/programs/borne_fit.cap"
make_ minding $(bare $(without "likeness feeling anyone tape outline oval scenes touch")) $EASEL "$N/programs/minding.cap"
make_ chins $(bare $(without "likeness feeling anyone tape oval scenes touch")) $EASEL "$N/programs/chins.cap"
make_ turns $(bare $(without "likeness feeling anyone outline oval scenes touch")) "$N/programs/turns.cap"
make_ glance $(bare $(without "likeness outline tape touch feeling")) "$N/programs/glance.cap"
make_ faces $(bare $(without "likeness outline tape touch feeling")) "$N/programs/faces.cap"
make_ crowd $(bare $(without "likeness outline tape touch feeling")) "$N/programs/crowd.cap"
make_ people $(bare $(without "likeness outline tape touch feeling")) "$N/programs/people.cap"
make_ play $(bare $(without "likeness outline tape touch feeling")) "$N/programs/play.cap"
make_ match $MATCHES "$N/programs/match.cap"
make_ figure $MATCH_ "$N/football/match/figure.cap"
make_ mover $MOVER_ "$N/football/match/mover.cap"
make_ write_fan $LEAN_ $CROWD "$N/crowd/programs/write.cap"
make_ look_fan $LEAN_ $CROWD "$N/crowd/programs/look.cap"
make_ crowd_checks $LEAN_ $CROWD $N/lib/tape.cap "$N/crowd/programs/checks.cap"; "$N/build/crowd_checks" || bad=1
make_ squad_checks $(leaving apart $MOVER_) "$N/football/match/checks.cap"; "$N/build/squad_checks" || bad=1
# Two in contact, skin against skin: a tackle from the side, and a ruck contest.
make_ contact_checks $MOVER_ "$N/football/match/contact_checks.cap"; for k in 1 3; do ( cd "$N/football/takes"; ../../build/contact_checks $k ) || bad=1; done
# A whole match: the score, the running and the temperaments, about a minute through C and several in the native compiler's program.
make_ whole_match $ACTS_ "$N/football/game/match.cap"
make_ cast $ACTS_ "$N/football/game/cast.cap"; ( cd "$N/football/takes"; ../../build/cast 8 1124300 100 97 && ../../build/cast 8 1040200 60 97 ) || bad=1
make_ dressed $DRESSED_ "$N/football/game/dressed.cap"
make_ parted $MOVER_ "$N/football/game/acted.cap" "$N/football/game/parted.cap"
make_ game_checks $ACTS_ "$N/football/game/checks.cap"; ( cd "$N/football/takes"; ../../build/game_checks ) || bad=1
make_ breath_checks $(bare $(without "likeness feeling anyone outline scenes")) "$N/programs/breath_checks.cap"; "$N/build/breath_checks" || bad=1
make_ lung_checks $AIR "$N/programs/lung_checks.cap"; "$N/build/lung_checks" || bad=1
make_ sheet $(without "touch outline") $EASEL "$N/programs/sheet.cap"
make_ jog $(bare $(without "likeness feeling anyone tape outline touch")) $EASEL "$N/programs/jog.cap"
for f in "$N"/refused/*.cap "$N"/training/refused/*.cap; do
    want=$(sed -n '1s|^// REFUSED: ||p' "$f")
    if said=$(build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/refused" $TRAINED "$f" 2>&1); then echo "FAIL: accepted: $f"; bad=1
    elif printf '%s' "$said" | grep -Eq "$want"; then echo "PASS: the compiler refuses to $(basename "$f" .cap | tr _ ' ')"
    else echo "FAIL: refused for another reason: $f"; printf '%s\n' "$said" | head -3; bad=1; fi
done
exit $bad
