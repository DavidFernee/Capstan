#!/bin/sh
# From a string quartet's sheet of music to what every player's hands do: all practise and play at once, each on its own core.
#   research/keel-hands/strung.sh OUT_FOLDER SCORE.xml [TEMPO] [TRIES] [LILT] [LEADER]     from anywhere, after `make native`
# TEMPO: thousandths of a crotchet a minute, 0 for the score's own. TRIES: how often a note is gone over. LILT: 0 for none, 8 for a good deal. LEADER: which part leads, from 0, or -1 for whoever has the tune.
# The parts are two violins, a viola and a cello, in that order, and a second cello if there are five. Makes first.txt, second.txt, viola.txt, cello.txt and cello2.txt, which research/keel-physics turns into sound, and how-it-went.txt, a line a note.
set -eu
[ $# -ge 2 ] || { sed -n 3p "$0"; exit 2; }
mkdir -p "$1"; out=$(realpath "$1"); score=$(realpath "$2"); tempo=${3:-0}; tries=${4:-12}; lilt=${5:-0}; leader=${6:--1}
cd "$(dirname "$0")/../.."; N=research/keel-hands; B=$N/build/strung; mkdir -p "$B"; . "$N/sources.sh"
set -- $STRUNG "$N/programs/strung_rows.cap"
new=1; if [ -x "$B/strung_rows" ]; then new=; for s in "$@"; do if [ "$s" -nt "$B/strung_rows" ]; then new=1; fi; done; fi
if [ -n "$new" ]; then
    cc=$(command -v clang || command -v gcc || true)          # through C it plays three or four times as fast, and the same to the last bit
    if [ -n "$cc" ]; then build/capstanc build --release --strict -o "$B/strung_rows.c" "$@"; "$cc" -O3 -w -fPIE -static-pie -I runtime -o "$B/strung_rows" "$B/strung_rows.c" -lm -lpthread
    else build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$B/strung_rows" "$@"; fi; chmod 700 "$B/strung_rows"; fi
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT; jobs=
five=; if [ "$(grep -o "<score-part " "$score" | wc -l)" -gt 4 ]; then five=cello2; fi
for w in "0 0" "1 0" "2 1" "3 2" ${five:+"4 2"}; do python3 -I bin/capstan-launch "$B/strung_rows" "$score" $w "$leader" 0 "$tempo" "$tries" "$lilt" > "$t/${w% *}" & jobs="$jobs $!"; done
for j in $jobs; do wait "$j"; done
: > "$out/how-it-went.txt"; i=0; for p in first second viola cello $five; do awk '/^ms string/{on=1} on' "$t/$i" > "$out/$p.txt"; grep ' cost ' "$t/$i" | sed "s/^/$p: /" >> "$out/how-it-went.txt" || true; i=$((i+1)); done
