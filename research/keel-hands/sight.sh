#!/bin/sh
# From a sheet of music to what every player's hands do, as quickly as this computer can: each hand, the breath and the foot worked out at once, each on its own core.
#   research/keel-hands/sight.sh OUT_FOLDER SCORE.xml [SOLO] [BARS] [TEMPO] [TRIES] [LOOKS]     from anywhere, after `make native`
# SOLO: which part has the tune, from 0 (a clarinet), or -1 for the piano alone, or -2 for the piano alone in strict time, for dancers; the piano is the last part. BARS: how many, 0 for all. TEMPO: thousandths of a crotchet a minute, 0 for the score's own.
# TRIES: how often a hand goes back over a wrong note. LOOKS: how often, ms, to note where both hands are, for drawing them: that makes hands.txt, in the form research/keel-studio reads.
# Makes solo.txt and piano.txt, which research/keel-physics/play.sh turns into sound, and how-it-went.txt.
set -eu
[ $# -ge 2 ] || { sed -n 3p "$0"; exit 2; }
mkdir -p "$1"; out=$(realpath "$1"); score=$(realpath "$2"); solo=${3:-0}; bars=${4:-0}; tempo=${5:-0}; tries=${6:-9}; looks=${7:-0}
cd "$(dirname "$0")/../.."; N=research/keel-hands; B=$N/build/sight; mkdir -p "$B"; . "$N/sources.sh"
set -- $SIGHT "$N/programs/sight_rows.cap"
new=1; if [ -x "$B/sight_rows" ]; then new=; for s in "$@"; do if [ "$s" -nt "$B/sight_rows" ]; then new=1; fi; done; fi
if [ -n "$new" ]; then
    cc=$(command -v clang || command -v gcc || true)          # through C it plays three or four times as fast, and the same to the last bit
    if [ -n "$cc" ]; then build/capstanc build --release --strict -o "$B/sight_rows.c" "$@"; "$cc" -O3 -w -fPIE -static-pie -I runtime -o "$B/sight_rows" "$B/sight_rows.c" -lm -lpthread
    else build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$B/sight_rows" "$@"; fi; chmod 700 "$B/sight_rows"; fi
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT; jobs=; who="1 2 3"; if [ "$solo" -ge 0 ]; then who="0 1 2 3"; fi
for w in $who; do python3 -I bin/capstan-launch "$B/sight_rows" "$score" "$solo" "$bars" "$tempo" "$w" "$tries" "$looks" > "$t/$w" & jobs="$jobs $!"; done
for j in $jobs; do wait "$j"; done
if [ "$solo" -ge 0 ]; then cp "$t/0" "$out/solo.txt"; fi
{ echo "piano grand"; cat "$t/1" "$t/2" "$t/3" | grep -v '^[#@!]' | sort -n -s -k1,1; } > "$out/piano.txt"
{ echo "right hand $(grep '^#' "$t/1")"; echo "left hand $(grep '^#' "$t/2")"; } | sed 's/# //' | tee "$out/how-it-went.txt"
# Both hands together: 44, how often and when the music begins; each moment, the left hand's 25 numbers, the right's, how many keys are down and which; -1; every string struck.
if [ "$looks" -gt 0 ]; then { printf '44 %s 1400' "$looks"
    awk 'FNR==1{hand+=1} $1=="@"{k=FNR; if(hand==1){n+=1; left[n]=$0; next} m+=1; $0=left[m] " | " $0; row=""; keys=""; down=0; side=0; i=1
        while(i<=NF){if($i=="@"){i+=2; for(j=0;j<25;j+=1){row=row " " $(i+j)} i+=25; while(i<=NF&&$i!="|"){keys=keys " " $i " " $(i+1); down+=1; i+=2} i+=1} else {i+=1}} printf "%s %d%s", row, down, keys}' "$t/2" "$t/1"
    printf ' -1'; cat "$t/1" "$t/2" | awk '$1=="!"{printf " %s %s %s %s", $2, $3, $4, $5}'; echo; } > "$out/hands.txt"; fi
