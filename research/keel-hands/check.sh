#!/bin/sh
# Builds Keel's hands with the native Capstan compiler (no C compiler, no other language), runs what can be measured, and requires the
# compiler to refuse each program in refused/ for the reason on its first line.
#   research/keel-hands/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-hands; mkdir -p "$N/build"
. "$N/sources.sh"
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
bad=0
make_ checks $SEEN "$N/programs/checks.cap"
make_ instrument_checks $PLAYED "$N/programs/instrument_checks.cap"
make_ hands $SEEN "$N/programs/hands.cap"
make_ chopin $PIANO "$N/programs/chopin.cap"
make_ squeeze $HELD "$N/programs/squeeze.cap"
make_ squeeze_film $HELD "$N/programs/squeeze_film.cap"
make_ line $ON_LINE "$N/programs/line.cap"
make_ belayed $ON_LINE "$N/programs/belayed.cap"
make_ club $ON_LINE "$N/programs/club.cap"
make_ slice $AT_BOARD "$N/programs/slice.cap"
make_ worn $SEEN "$N/programs/worn.cap"
make_ pinch $GRIPPED "$N/programs/pinch.cap"
make_ pipe_film $PIPED "$N/programs/pipe_film.cap"
make_ line_learn $LINE "$N/programs/line_learn.cap"
make_ rehearse $MOVING $SQUEEZED "$N/programs/rehearse.cap"
make_ record $RECORDED "$N/programs/record.cap"
make_ orchestra_checks $ORCHESTRA "$N/programs/orchestra_checks.cap"
make_ wind_film $TURNED "$N/programs/wind_film.cap"
make_ violin_film $FIDDLED "$N/programs/violin_film.cap"
make_ wind_rows $MOVING $WINDED "$N/programs/wind_rows.cap"
make_ violin_rows $MOVING $BOWED "$N/programs/violin_rows.cap"
make_ piano_rows $ORCHESTRA "$N/programs/piano_rows.cap"
make_ strung_checks $STRUNG "$N/programs/strung_checks.cap"
make_ drum_rows $MOVING $DRUMMED "$N/programs/drum_rows.cap"
# Each of these is on its own, so they run side by side; what they say is kept and shown in order.
"$N/build/checks" >"$N/build/said-hands" & a=$!
"$N/build/instrument_checks" 0 >"$N/build/said-0" & b=$!
"$N/build/instrument_checks" 1 >"$N/build/said-1" & c=$!
"$N/build/instrument_checks" 2 >"$N/build/said-2" & d=$!
"$N/build/instrument_checks" 3 >"$N/build/said-3" & e=$!
"$N/build/instrument_checks" 4 >"$N/build/said-4" & f4=$!
"$N/build/instrument_checks" 5 >"$N/build/said-5" & f5=$!
"$N/build/instrument_checks" 6 >"$N/build/said-6" & f6=$!
"$N/build/instrument_checks" 7 >"$N/build/said-7" & f7=$!
if [ -f research/keel-movement/lib/bach.cap ]; then make_ versuch $VERSUCH "$N/programs/versuch.cap"; make_ scale_film $PIANO $BACH "$N/programs/scale_film.cap"; make_ piece_film $PIANO $BACH "$N/programs/piece_film.cap"; make_ pieces $VERSUCH $N/lib/piece.cap "$N/programs/pieces.cap"
    said=$("$N/build/versuch" 300 0 200 6); echo "$said"; case $said in *"1 without a fault") echo "PASS: C. P. E. Bach's C major, every note and no other key";; *) echo "FAIL: C. P. E. Bach's C major"; bad=1;; esac
    if [ -f research/keel-movement/lib/bach_passages.cap ]; then make_ passages $PASSAGES "$N/programs/passages.cap"
        said=$("$N/build/passages" 300 219 400 1); echo "$said"; case $said in *"1 without a fault; notes held for 9"[0-9]"%"* | *"1 without a fault; notes held for 100%"*) echo "PASS: one of C. P. E. Bach's four-note chords, every note, no other key, and held as long as written";; *) echo "FAIL: C. P. E. Bach's four-note chord"; bad=1;; esac
    else echo "NOT CHECKED: C. P. E. Bach's chords and held notes, because their table in research/keel-movement (#1366) is not here"; fi
else echo "NOT CHECKED: C. P. E. Bach's scales, because his table in research/keel-movement (#1366) is not here"; fi
if [ -f research/keel-movement/lib/movement.cap ]; then make_ asked $ASKED "$N/programs/asked.cap"; "$N/build/asked" || bad=1; else echo "NOT CHECKED: the shanty as a movement for robots, because research/keel-movement (#1366) is not here"; fi
for p in $a $b $c $d $e $f4 $f5 $f6 $f7; do wait "$p" || bad=1; done
cat "$N/build/said-hands" "$N/build/said-0" "$N/build/said-1" "$N/build/said-2" "$N/build/said-3" "$N/build/said-4" "$N/build/said-5" "$N/build/said-6" "$N/build/said-7"
said=$("$N/build/pinch" 1); echo "$said"; case $said in *FAIL*) bad=1;; esac
# The orchestra, one instrument to a program, four at a time.
seq 0 14 | xargs -P 4 -I{} "$N/build/orchestra_checks" {} || bad=1
# String players at a sheet of music: two of Haydn's, and one of our own that is played.
for s in "haydn-op76-3-theme theme" "haydn-op76-1-opening opening" "plucked plucked" "strummed strummed" "repeats repeats" "bach-bwv1007-prelude prelude" "bach-bwv1009-bourree bourree" "bach-bwv1007-sarabande sarabande" "bach-bwv1009-bourree fingers"; do said=$(python3 -I bin/capstan-launch "$N/build/strung_checks" "$N/scores/${s% *}.xml" "${s#* }") || bad=1; printf '%s\n' "$said" | grep -v ' cost ' || bad=1; done
for f in "$N"/refused/*.cap; do
    want=$(sed -n '1s|^// REFUSED: ||p' "$f")
    if said=$(build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/refused" $MOVING "$f" 2>&1); then echo "FAIL: accepted: $f"; bad=1
    elif printf '%s' "$said" | grep -Eq "$want"; then echo "PASS: the compiler refuses to $(basename "$f" .cap | tr _ ' ')"
    else echo "FAIL: refused for another reason: $f"; printf '%s\n' "$said" | head -3; bad=1; fi
done
exit $bad
