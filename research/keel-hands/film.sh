#!/bin/bash
# The shanty as a film with its own sound.     film.sh PLAYER_PROGRAM SOUND.wav OUT.mp4 [FIRST LAST RUNS WIDE SAMPLES VIEW]
#
# PLAYER_PROGRAM is programs/squeeze_film.cap built with $HELD, SOUND.wav what programs/shanty_sound.cap wrote at the same speed. Pictures are
# 25 a second; RUNS of them are made side by side, and the piece of sound that belongs to them is laid under them. Needs ffmpeg.
set -eu
prog=$(realpath "$1"); sound=$(realpath "$2"); out=$(realpath -m "$3"); first=${4:-10}; last=${5:-200}; runs=${6:-3}; wide=${7:-640}; samples=${8:-8}; view=${9:-0}
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT; mkdir "$work/frames"; cd "$work"; jobs_=()
for ((i = 0; i < runs; i++)); do "$prog" 100 $((first + i)) "$last" "$runs" "$samples" "$wide" "$view" & jobs_+=($!); done
for j in "${jobs_[@]}"; do wait "$j"; done
ffmpeg -y -loglevel error -framerate 25 -start_number $((10000 + first)) -i frames/%05d.png \
    -ss "$(printf '%d.%02d' $((first / 25)) $((first % 25 * 4)))" -i "$sound" -shortest -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart "$out"
