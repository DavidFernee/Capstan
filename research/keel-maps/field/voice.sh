#!/bin/sh
# Adds one recorded voice to the end of the baked reel, and its place to the list. Usage: voice.sh REEL.wav REEL.txt VOICE.wav NAME OUT-FOLDER
# REEL.txt is what bake_sound.cap printed; VOICE.wav is stereo, 48,000 a second. The recording itself is not in the repository.
set -eu
at=$(ffprobe -v error -show_entries stream=duration_ts -of default=nw=1:nk=1 "$1"); n=$(ffprobe -v error -show_entries stream=duration_ts -of default=nw=1:nk=1 "$3")
{ cat "$2"; echo "$4 0 $at $n"; } | awk 'BEGIN{printf "["}{printf "%s[\"%s %s\",%s,%s]",(NR>1?",":""),$1,$2,$3,$4}END{print "]"}' > "$5/sounds.json"
ffmpeg -v error -y -i "$1" -i "$3" -filter_complex '[0:a][1:a]concat=n=2:v=0:a=1' -b:a 128k "$5/sounds.mp3"
