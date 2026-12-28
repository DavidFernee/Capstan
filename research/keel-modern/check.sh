#!/bin/sh
# Builds Keel's modern clothes with the Capstan compiler, hangs a shirt on a man and a woman in several ways of buttoning it, wet and dry, and a jacket,
# requires each to behave as cloth does; reads through the outfits the library chooses, writes one down for a crowd and reads it back; and requires the compiler to refuse each program in refused/ for the reason on its first line.
#   research/keel-modern/check.sh          after `make`, from anywhere
# Through C, since the compiler's own machine code is several times slower at this.
set -eu
cd "$(dirname "$0")/../.."; M=research/keel-modern; mkdir -p "$M/build"
. "$M/sources.sh"
. research/keel/making.sh; ONLY_C=1; make_() { out=$1; shift; made "$M/build/$out" "$@"; }
for p in checks photo hang rack; do make_ $p $MODERN "$M/programs/$p.cap" & done; for p in worn polo_seen suit_seen chosen waist_checks; do make_ $p $CHOSEN "$M/programs/$p.cap" & done; wait
make_ handed $HANDED "$M/programs/handed.cap" & make_ packed $PACKED "$M/programs/packed.cap" & make_ seated $SEATED "$M/programs/seated.cap" & wait
make_ slid $SLID "$M/programs/slid.cap"
bad=0; T=$(mktemp -d)
# WHO MASK RAIN: two at a time, half a minute each
set -- "4 127 0" "4 126 0" "4 124 0" "4 120 0" "4 112 0" "4 0 0" "4 8 0" "4 42 0" "1 127 0" "1 112 0" "1 0 0" "4 120 60" "1 120 60" "4 260 0" "1 260 0" "4 401 0" "4 402 0" "1 401 0" "1 402 0"
while [ $# -gt 0 ]; do
    a=$1; shift; b=${1-}; [ $# -eq 0 ] || shift
    "$M/build/checks" $a > "$T/a" 2>&1 & A=$!; B=; if [ -n "$b" ]; then "$M/build/checks" $b > "$T/b" 2>&1 & B=$!; fi
    wait $A || bad=1; cat "$T/a"; if [ -n "$B" ]; then wait $B || bad=1; cat "$T/b"; fi
done
"$M/build/chosen" || bad=1
# WHO OUTFIT: a jacket over a shirt or jumper, two and a half minutes each
"$M/build/waist_checks" 12087 5 1 & A=$!; "$M/build/waist_checks" 22136 5 1 & B=$!; wait $A || bad=1; wait $B || bad=1
# Fan 1050 of keel-athletes/crowd, a woman, on a cold day: a skirt, a jumper and a scarf. A file cut short must be refused.
B=$PWD/$M/build
if "$B/packed" 1050 300 1 1496 73 27 533 193 104 516 20000 > "$T/a.kwn" && (cd "$T" && "$B/seated" 1050 1 a.kwn 64 1); then echo "PASS: an outfit written down and read back, and little of it drawn out into spikes with the arms up"; else echo "FAIL: an outfit written down"; bad=1; fi
# The same with its sleeves let slide: with the arms up no more than two thirds as much of it may be drawn out as before.
drawn_out() { (cd "$T" && "$B/seated" 1050 1 "$1" 64 1) | sed -n 's/.*, \([0-9]*\) spikes$/\1/p' | sed -n 6p; }
if (cd "$T" && "$B/slid" 1050 1 a.kwn) > "$T/c.kwn" && was=$(drawn_out a.kwn) && now=$(drawn_out c.kwn) && [ "$((now*3))" -le "$((was*2))" ]; then echo "PASS: a sleeve slides on a raised arm: $now threads drawn out, where $was were"; else echo "FAIL: a sleeve is drawn out by a raised arm"; bad=1; fi
head -c 500000 "$T/a.kwn" > "$T/b.kwn"; said=$(cd "$T" && "$B/seated" 1050 1 b.kwn 64 1) || true
if [ "$said" = "not an outfit" ]; then echo "PASS: half an outfit is refused"; else echo "FAIL: half an outfit is read"; bad=1; fi
rm -rf "$T"
for f in "$M"/refused/*.cap; do
    want=$(sed -n '1s|^// REFUSED: ||p' "$f")
    if said=$(build/capstanc build --release -o "$M/build/refused.c" $(python3 -I "$N/whittle.py" "$M/build/whittled/refused" $MODERN "$f") 2>&1); then echo "FAIL: accepted: $f"; bad=1
    elif printf '%s' "$said" | grep -Eq "$want"; then echo "PASS: the compiler refuses to $(basename "$f" .cap | tr _ ' ')"
    else echo "FAIL: refused for another reason: $f"; printf '%s\n' "$said" | head -3; bad=1; fi
done
exit $bad
