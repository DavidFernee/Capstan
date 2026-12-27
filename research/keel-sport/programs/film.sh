#!/bin/sh
# A film of a drop punt from one footballer to another, who runs in and marks it, on the Melbourne Cricket Ground: 25 pictures a second, joined by ffmpeg.
#   research/keel-sport/programs/film.sh OUT.mp4 W H SAMPLES PLATE [WORKERS]          SAMPLES: for what moves, in every picture; PLATE: for what does not, traced once by each worker
# FROM and MANY, ms from the kick to the first picture and how many pictures, may be set; so may VIEW, a camera as programs/film_photo has it: X Y Z AX AY AZ ACROSS. Each worker holds the whole ground, and at 1280 by 720 two at once ran out of 13 GB: one for every 9 GB free, unless WORKERS says.
# MOVER and FILM_PHOTO name the two built programs.
set -eu
[ $# -ge 5 ] || { sed -n 2,5p "$0"; exit 2; }
here=$(cd "$(dirname "$0")/.." && pwd); out=$1 w=$2 h=$3 samples=$4 plate=$5
case $out in /*) ;; *) out=$PWD/$out;; esac
free=$(awk '/^MemAvailable/{print int($2*85/100)}' /proc/meminfo 2>/dev/null || echo 8000000); room=$((free/9000000)); [ "$room" -ge 1 ] || room=1
cpus=$(getconf _NPROCESSORS_ONLN); [ "$room" -le "$cpus" ] || room=$cpus; workers=${6:-$room}
mover=${MOVER:-$here/build/mover}; photo=${FILM_PHOTO:-$here/build/film_photo}; from=${FROM:--1000}; many=${MANY:-100}
"$here/programs/crowd.sh"; cd "$here/build/figures"; stamp=$(cksum < "$mover" | cut -d' ' -f1); part=$(mktemp -d); trap 'rm -rf "$part"' EXIT INT TERM
# She who kicks is far from the camera and is made coarser; she who marks it is near.
kicker=${stamp}_kicker.kfm marker=${stamp}_marker.kfm; pids=
[ -s "$kicker" ] || { "$mover" 0 5 9 40 4500 40 2400 3000 > "$kicker.part" && mv "$kicker.part" "$kicker"; } & pids=$!
[ -s "$marker" ] || { "$mover" 0 13 4 40 2200 8 4000 1600 > "$marker.part" && mv "$marker.part" "$marker"; } & pids="$pids $!"
for p in $pids; do wait "$p"; done; pids=; i=0; mine=$(($$*100))
while [ "$i" -lt "$workers" ]; do a=$((many*i/workers)); b=$((many*(i+1)/workers))
    CAPSTAN_MAX_HEAP=${CAPSTAN_MAX_HEAP:-$((free/workers*1024))} "$photo" $((mine+i)) 0 ${VIEW:-46500 1700 1000 37000 1800 -4000 10500} "$w" "$h" "$samples" "$plate" 870 $((from+a*40)) 40 $((b-a)) "$kicker" 9000 -4000 270 "$marker" 30000 & pids="$pids $!"; i=$((i+1))
done
for p in $pids; do wait "$p"; done
k=0; for f in picture_$$[0-9][0-9]_*.png; do mv "$f" "$part/$(printf %06d "$k").png"; k=$((k+1)); done
[ "$k" -eq "$many" ] || { echo "some pictures are missing" >&2; exit 1; }
ffmpeg -loglevel error -y -framerate 25 -i "$part/%06d.png" -c:v libx264 -crf 17 -pix_fmt yuv420p -movflags +faststart "$out"
