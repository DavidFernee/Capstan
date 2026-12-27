#!/bin/sh
# Builds every program with the native Capstan compiler (no C compiler, no other language) and runs the checks, then one style in a hundred of the
# catalogue. This script only starts Capstan programs.
#   research/keel-hair/check.sh          after `make native`, from anywhere
#   research/keel-hair/check.sh all      makes every style: an hour or more
set -eu
cd "$(dirname "$0")/../.."; . research/keel-hair/sources.sh; mkdir -p "$N/build"
build(){ p=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$p" "$@" "$N/programs/$p.cap"; chmod 700 "$N/build/$p"; }
build checks $UNDRAWN "$N/programs/tester.cap"; build checks_light $DRAWN "$N/programs/tester.cap"
for p in sweep list_styles sheet weather_sheet trial hello_hair portrait meter through beards; do build "$p" $DRAWN; done
"$N/build/checks"; "$N/build/checks_light"
# On the shared people of research/keel-athletes: whether hair keeps inside a hat, and whether it swings. Two programs, for the hats' people do not move.
on_people(){ p=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o research/keel-hair/build/"$p" "$@" research/keel-hair/onto/"$p".cap; chmod 700 research/keel-hair/build/"$p"; }
( N=research/keel-athletes; . "$N/sources.sh"; UNUSED_="likeness outline tape girths moments posing touch sports scenes anyone three plays"
  on_people hat_checks $(without "$UNUSED_ borne") research/keel-hair/onto/under_hat.cap
  on_people arm_checks $(without "$UNUSED_ borne")
  on_people swing_checks $(bare $(without "$UNUSED_ gait")) research/keel-hair/lib/proof.cap )
"$N/build/hat_checks"; "$N/build/arm_checks"; for s in 0 1 2; do "$N/build/swing_checks" "$s"; done
if [ "${1:-}" = all ]; then "$N/build/sweep" 0 1; "$N/build/through" 0 1; else "$N/build/sweep" 7 100; fi
