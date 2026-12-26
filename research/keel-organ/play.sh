#!/bin/sh
# Plays a piece on the organ and makes a sound file of it.      play.sh ORGAN PIECE STOPS OUT.wav [dry|church|some]
# Everything heard is worked out by programs/play.cap. What follows it here only adds the four shares up and puts them in a file.
set -eu
case "$4" in /*) out=$4;; *) out=$(pwd)/$4;; esac
here=$(cd "$(dirname "$0")" && pwd); cd "$here/../.."; N=research/keel-organ; . "$N/sources.sh"; mkdir -p "$N/build"
build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/play" $PLAYED "$N/programs/play.cap"; chmod 700 "$N/build/play"
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT; jobs=""
for part in 0 1 2 3; do "$N/build/play" "$1" "$2" "$3" "${5:-church}" $part 4 > "$work/$part" & jobs="$jobs $!"; done
for job in $jobs; do wait "$job" || { grep -h "speak" "$work"/?; exit 1; }; done
python3 -I "$here/file.py" "$out" "$work/0" "$work/1" "$work/2" "$work/3" 
