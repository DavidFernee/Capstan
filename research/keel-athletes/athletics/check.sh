#!/bin/sh
# Builds Keel's athletics with the native Capstan compiler (no C compiler, no other language), runs what can be measured, and requires the
# compiler to refuse each program in refused/ for the reason on its first line.
#   research/keel-athletes/athletics/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../../.."; N=research/keel-athletes; . "$N/sources.sh"; . "$N/gymnastics/sources.sh"; . "$N/athletics/sources.sh"; B=$A_/build; mkdir -p "$B"
make_() { out=$1; shift; rm -f "$B/$out"; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$B/$out" "$@"; chmod 700 "$B/$out"; }
bad=0
make_ sprint_checks $SKILLED $SPRINT "$A_/programs/sprint_checks.cap" &
make_ sprinting_checks $SKILLED $POSSIBLE $SPRINT $SPRINTING "$A_/programs/sprinting_checks.cap" &
make_ leap_checks $SKILLED $POSSIBLE $SPRINT $SPRINTING $LEAP "$A_/programs/leap_checks.cap" &
make_ put_checks $SKILLED $POSSIBLE $SPRINT $SPRINTING $PUT "$A_/programs/put_checks.cap" &
make_ discus_checks $SKILLED $POSSIBLE $SPRINT $SPRINTING $PUT $FLYING $DISCUS "$A_/programs/discus_checks.cap" &
make_ hurdle_checks $SKILLED $POSSIBLE $SPRINT $SPRINTING $LEAP $HURDLE "$A_/programs/hurdle_checks.cap" &
make_ flop_checks $SKILLED $POSSIBLE $SPRINT $SPRINTING $LEAP $FLYING $FLOP "$A_/programs/flop_checks.cap" &
make_ training_checks $SKILLED $POSSIBLE $SPRINT $SPRINTING "$A_/programs/training_checks.cap" &
wait
# The high jump takes a minute or two: men, women and their training side by side.
for w in 0 1 2; do { "$B/flop_checks" $w > "$B/flop_checks_$w.txt"; echo $? > "$B/flop_checks_$w.end"; } & done
for p in sprint_checks sprinting_checks training_checks leap_checks put_checks discus_checks hurdle_checks; do "$B/$p" || bad=1; done
wait
for w in 0 1 2; do cat "$B/flop_checks_$w.txt"; [ "$(cat "$B/flop_checks_$w.end")" = 0 ] || bad=1; done
for f in "$A_"/refused/*.cap; do
    want=$(sed -n '1s|^// REFUSED: ||p' "$f")
    if said=$(build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$B/refused" $SKILLED $SPRINT "$f" 2>&1); then echo "FAIL: accepted: $f"; bad=1
    elif printf '%s' "$said" | grep -Eq "$want"; then echo "PASS: the compiler refuses to $(basename "$f" .cap | tr _ ' ')"
    else echo "FAIL: refused for another reason: $f"; printf '%s\n' "$said" | head -3; bad=1; fi
done
exit $bad
