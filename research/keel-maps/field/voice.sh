#!/bin/sh
# Adds recorded voices to the end of the baked reel, and their places to the list.
#   voice.sh REEL.wav REEL.txt OUT-FOLDER NAME=VOICE.wav...
# REEL.txt is what bake_sound.cap printed; voices are stereo, 48,000 a second. The recordings themselves are not in the repository.
set -eu
frames() { ffprobe -v error -show_entries stream=duration_ts -of default=nw=1:nk=1 "$1"; }
reel=$1; list=$2; out=$3; shift 3; at=$(frames "$reel"); t=$(mktemp -d); cp "$list" "$t/list"; echo "file '$(realpath "$reel")'" > "$t/files"
for v in "$@"; do f=${v#*=}; n=$(frames "$f"); echo "${v%%=*} 0 $at $n" >> "$t/list"; echo "file '$(realpath "$f")'" >> "$t/files"; at=$((at + n)); done
awk 'BEGIN{printf "["}{printf "%s[\"%s %s\",%s,%s]",(NR>1?",":""),$1,$2,$3,$4}END{print "]"}' "$t/list" > "$out/sounds.json"
ffmpeg -v error -y -f concat -safe 0 -i "$t/files" -b:a 128k "$out/sounds.mp3"; rm -r "$t"
