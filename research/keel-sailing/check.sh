#!/bin/sh
# Builds Keel's sailing library with the native Capstan compiler (no C compiler, no other language) and runs everything it is held to.
#   research/keel-sailing/check.sh          after `make native`, from anywhere. A few minutes on four cores.
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-sailing; mkdir -p "$N/build"
. "$N/sources.sh"; body_sources; bad=0
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
make_ foil_checks $SAILING $T "$N/programs/foil_checks.cap" & a=$!
make_ dinghy_checks $SAILING $T "$N/programs/dinghy_checks.cap" & b=$!
make_ ship_checks $SAILING $T "$N/programs/ship_checks.cap" & c=$!
make_ crew_checks $SAILING $T "$N/programs/crew_checks.cap" & d=$!
wait $a; wait $b; wait $c; wait $d
make_ errand_checks $SAILING $T "$N/programs/errand_checks.cap"
make_ berth_checks $PLACED $DINGHY $T $ABLE "$N/programs/berth_checks.cap" & a=$!
make_ seat_checks $PLAINLY $DINGHY "$N/lib/dinghy_drawn.cap" "$N/programs/seat_checks.cap" & b=$!
make_ aboard $DRAWN $DINGHY "$N/lib/dinghy_drawn.cap" "$N/lib/plain.cap" "$N/lib/deckhand.cap" "$N/programs/aboard.cap" & c=$!
wait $a; wait $b; wait $c
make_ belaying_checks $BELAYS $SAILING $T "$N/programs/belaying_checks.cap" & a=$!
make_ pin_checks $PLACED $T $ABLE $PIN_SIDE "$N/programs/pin_checks.cap" & b=$!
make_ belaying_look $DRAWN "$N/lib/plain.cap" "$N/lib/deckhand.cap" $PIN_SIDE "$N/programs/belaying_look.cap" & c=$!
wait $a; wait $b; wait $c
make_ ratline_checks $PLACED $T $ABLE $ALOFT "$N/programs/ratline_checks.cap" & a=$!
make_ yard_checks $PLACED $T $ABLE $ALOFT "$N/programs/yard_checks.cap" & b=$!
make_ ratline_look $DRAWN "$N/lib/plain.cap" "$N/lib/deckhand.cap" $ALOFT "$N/programs/ratline_look.cap" & c=$!
make_ yard_look $DRAWN "$N/lib/plain.cap" "$N/lib/deckhand.cap" $ALOFT "$N/programs/yard_look.cap" & d=$!
wait $a; wait $b; wait $c; wait $d
make_ rail_checks $PLACED $T $ABLE $ALOFT "$N/programs/rail_checks.cap" & a=$!
make_ rail_look $DRAWN "$N/lib/plain.cap" "$N/lib/deckhand.cap" $ALOFT "$N/programs/rail_look.cap" & b=$!
wait $a; wait $b
make_ crossing_checks $WALKING $T "$N/programs/crossing_checks.cap" & a=$!
make_ crossing_look $SEEN_WALKING "$N/lib/plain.cap" "$N/programs/crossing_look.cap" & b=$!
wait $a; wait $b
make_ throw_checks $PLACED $T $ABLE $THROWS "$N/lib/at_the_throw.cap" "$N/programs/throw_checks.cap" & a=$!
make_ throw_look $PLAINLY "$N/lib/plain.cap" $THROWS "$N/lib/at_the_throw.cap" "$N/programs/throw_look.cap" & b=$!
wait $a; wait $b
make_ bollard_checks $PLACED $T $ABLE $MOORS "$N/lib/at_the_bollard.cap" "$N/programs/bollard_checks.cap" & a=$!
make_ bollard_look $PLAINLY "$N/lib/plain.cap" "$N/lib/rows.cap" $MOORS "$N/lib/at_the_bollard.cap" "$N/programs/bollard_look.cap" & b=$!
make_ bitts_checks $PLACED $T $ABLE $MOORS "$N/lib/at_the_bitts.cap" "$N/programs/bitts_checks.cap" & c=$!
make_ bitts_look $PLAINLY "$N/lib/plain.cap" "$N/lib/rows.cap" $MOORS "$N/lib/at_the_bitts.cap" "$N/programs/bitts_look.cap" & d=$!
wait $a; wait $b; wait $c; wait $d
make_ fender_checks $PLACED $T $ABLE $FENDS "$N/lib/at_the_fender.cap" "$N/programs/fender_checks.cap" & a=$!
make_ fender_look $PLAINLY "$N/lib/plain.cap" "$N/lib/rows.cap" $FENDS "$N/lib/at_the_fender.cap" "$N/programs/fender_look.cap" & b=$!
make_ lead_checks $PLACED $T $ABLE $LEADS "$N/lib/at_the_lead.cap" "$N/programs/lead_checks.cap" & c=$!
make_ lead_look $PLAINLY "$N/lib/plain.cap" "$N/lib/rows.cap" $LEADS "$N/lib/at_the_lead.cap" "$N/programs/lead_look.cap" & d=$!
wait $a; wait $b; wait $c; wait $d
make_ ready_checks $PLACED $T $ABLE $READIES "$N/lib/at_the_lead.cap" "$N/lib/at_the_throw.cap" "$N/lib/at_the_ready.cap" "$N/programs/ready_checks.cap" & a=$!
make_ ready_look $PLAINLY "$N/lib/plain.cap" "$N/lib/rows.cap" $READIES "$N/lib/at_the_lead.cap" "$N/lib/at_the_throw.cap" "$N/lib/at_the_ready.cap" "$N/programs/ready_look.cap" & b=$!
wait $a; wait $b
"$N/build/foil_checks" > "$N/build/foil.txt" & a=$!
"$N/build/dinghy_checks" > "$N/build/dinghy.txt" & b=$!
"$N/build/ship_checks" > "$N/build/ship.txt" & c=$!
"$N/build/crew_checks" > "$N/build/crew.txt" & d=$!
wait $a || bad=1; wait $b || bad=1; wait $c || bad=1; wait $d || bad=1
"$N/build/errand_checks" > "$N/build/errand.txt" & a=$!
"$N/build/belaying_checks" > "$N/build/belaying.txt" & b=$!
wait $a || bad=1; wait $b || bad=1
for who in 0 1 2; do
  "$N/build/berth_checks" $who > "$N/build/berth_$who.txt" & a=$!
  "$N/build/seat_checks" $who > "$N/build/seat_$who.txt" & b=$!
  "$N/build/crossing_checks" $who > "$N/build/crossing_$who.txt" & c=$!
  "$N/build/pin_checks" $who > "$N/build/pin_$who.txt" & d=$!
  wait $a || bad=1; wait $b || bad=1; wait $c || bad=1; wait $d || bad=1
  "$N/build/bollard_checks" $who > "$N/build/bollard_$who.txt" & e=$!
  "$N/build/ratline_checks" $who > "$N/build/ratline_$who.txt" & a=$!
  "$N/build/yard_checks" $who > "$N/build/yard_$who.txt" & b=$!
  "$N/build/rail_checks" $who > "$N/build/rail_$who.txt" & c=$!
  "$N/build/throw_checks" $who > "$N/build/throw_$who.txt" & d=$!
  wait $a || bad=1; wait $b || bad=1; wait $c || bad=1; wait $d || bad=1; wait $e || bad=1
done
"$N/build/bitts_checks" 0 > "$N/build/bitts_0.txt" & a=$!
"$N/build/bitts_checks" 1 > "$N/build/bitts_1.txt" & b=$!
"$N/build/bitts_checks" 2 > "$N/build/bitts_2.txt" & c=$!
wait $a || bad=1; wait $b || bad=1; wait $c || bad=1
"$N/build/fender_checks" 0 > "$N/build/fender_0.txt" & a=$!
"$N/build/fender_checks" 1 > "$N/build/fender_1.txt" & b=$!
"$N/build/fender_checks" 2 > "$N/build/fender_2.txt" & c=$!
wait $a || bad=1; wait $b || bad=1; wait $c || bad=1
"$N/build/lead_checks" 0 > "$N/build/lead_0.txt" & a=$!
"$N/build/lead_checks" 1 > "$N/build/lead_1.txt" & b=$!
"$N/build/lead_checks" 2 > "$N/build/lead_2.txt" & c=$!
wait $a || bad=1; wait $b || bad=1; wait $c || bad=1
"$N/build/ready_checks" 0 > "$N/build/ready_0.txt" & a=$!
"$N/build/ready_checks" 1 > "$N/build/ready_1.txt" & b=$!
"$N/build/ready_checks" 2 > "$N/build/ready_2.txt" & c=$!
wait $a || bad=1; wait $b || bad=1; wait $c || bad=1
for f in foil dinghy ship crew errand belaying pin_0 pin_1 pin_2 ratline_0 ratline_1 ratline_2 rail_0 rail_1 rail_2 throw_0 throw_1 throw_2 bollard_0 bollard_1 bollard_2 bitts_0 bitts_1 bitts_2 fender_0 fender_1 fender_2 lead_0 lead_1 lead_2 ready_0 ready_1 ready_2 yard_0 yard_1 yard_2 berth_0 berth_1 berth_2 seat_0 seat_1 seat_2 crossing_0 crossing_1 crossing_2; do grep FAIL "$N/build/$f.txt" || true; echo "$f: $(tail -n 1 "$N/build/$f.txt")"; done
exit $bad
