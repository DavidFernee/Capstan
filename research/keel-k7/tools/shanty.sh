#!/bin/bash
# The concertina's sound for the page: build/web/shanty.mp3.txt. Every reed is worked out by the hands library (research/keel-hands, #1312), so it wants a tree
# that has it: HANDS_TREE=/path/to/repository tools/shanty.sh. Needs ffmpeg. About five minutes.
set -eu
cd "$(dirname "$0")/../../.."; R=$PWD; HERS=$R/research/keel-k7; T=${HANDS_TREE:-$R}; test -f "$T/research/keel-hands/lib/reed.cap" || { echo "no hands library at $T/research/keel-hands"; exit 1; }
mkdir -p "$HERS/build/web" "$T/build"; cp "$HERS/tools/shanty_on_deck.cap" "$T/build/"; cd "$T"; N=research/keel-hands; . $N/sources.sh
"$R/build/capstanc" build --strict --release --root . -o "$HERS/build/shanty.c" ${REEDS/ lib\/halyard\/wave_write.cap/} build/shanty_on_deck.cap; cc -O2 -std=gnu11 -w -I"$R/runtime" "$HERS/build/shanty.c" -o "$HERS/build/shanty" -lm
[ -n "${KEPT:-}" ] || "$HERS/build/shanty" > "$HERS/build/shanty.txt"
python3 -I - "$HERS/build" <<'P'
import sys,wave,array
b=sys.argv[1];a=array.array('i',(int(x) for l in open(b+'/shanty.txt') for x in l.split()));m=max(map(abs,a)) or 1
w=wave.open(b+'/shanty.wav','wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(48000);w.writeframes(array.array('h',(x*27000//m if x>=0 else -(-x*27000//m) for x in a)).tobytes());w.close();print(len(a)//2/48000,'seconds, loudest',m)
P
ffmpeg -y -loglevel error -i "$HERS/build/shanty.wav" -c:a libmp3lame -b:a 96k "$HERS/build/shanty.mp3"; base64 -w 120 "$HERS/build/shanty.mp3" > "$HERS/build/web/shanty.mp3.txt"; ls -l "$HERS/build/web/shanty.mp3.txt"
