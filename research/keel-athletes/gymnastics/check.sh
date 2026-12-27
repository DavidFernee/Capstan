#!/bin/sh
# Builds Keel's gymnastics with the native Capstan compiler (no C compiler; Python only leaves out of the drawing program what it never uses), runs what can be measured, and requires the
# compiler to refuse each program in refused/ for the reason on its first line.
#   research/keel-athletes/gymnastics/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../../.."; N=research/keel-athletes; . "$N/sources.sh"; . "$N/gymnastics/sources.sh"; B=$G_/build; mkdir -p "$B"
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$B/$out" "$@"; chmod 700 "$B/$out"; }
bad=0
make_ flight_checks $MOVING $FLYING "$G_/programs/flight_checks.cap" & a=$!
make_ skill_checks $SKILLED $FLYING $HALL $WHO $ROUTINES $POSSIBLE "$G_/programs/skill_checks.cap" & b=$!
make_ practise $SKILLED $FLYING $HALL $WHO $ROUTINES "$G_/programs/practise.cap" & c=$!
wait $a || bad=1; wait $b || bad=1; wait $c || bad=1
make_ strip $SKILLED $EASEL lib/shroud/png.cap $FLYING $HALL $WHO $ROUTINES "$G_/lib/figure.cap" "$G_/programs/strip.cap" & a=$!
make_ gymnasts $(python3 -I "$N/whittle.py" "$N/build/whittled/gymnasts" $DRAWING "$G_/programs/gymnasts.cap") & b=$!
wait $a || bad=1; wait $b || bad=1
make_ drill_checks $SKILLED $FLYING $HALL $WHO $ROUTINES $POSSIBLE "$G_/programs/drill_checks.cap" || bad=1
"$B/flight_checks" > "$B/flight.txt" & a=$!
"$B/skill_checks" > "$B/skill.txt" & b=$!
"$B/drill_checks" > "$B/drill.txt" & c=$!
wait $a || bad=1; cat "$B/flight.txt"
wait $b || bad=1; cat "$B/skill.txt"
wait $c || bad=1; cat "$B/drill.txt"
for f in "$G_"/refused/*.cap; do
    want=$(sed -n '1s|^// REFUSED: ||p' "$f")
    if said=$(build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$B/refused" $SKILLED $FLYING $HALL $WHO $ROUTINES "$f" 2>&1); then echo "FAIL: accepted: $f"; bad=1
    elif printf '%s' "$said" | grep -Eq "$want"; then echo "PASS: the compiler refuses to $(basename "$f" .cap | tr _ ' ')"
    else echo "FAIL: refused for another reason: $f"; printf '%s\n' "$said" | head -3; bad=1; fi
done
exit $bad
