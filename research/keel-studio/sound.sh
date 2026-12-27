#!/bin/sh
# Makes sample/minuet.wav: what the piano sounds like as the two hands play it.     sound.sh HANDS SOUND          with a third word, barre or floor, sample/lesson-barre.wav or lesson-floor.wav: the teacher's calls over it
#   HANDS: a checkout of lane/keel/hands (#1312), whose strings, hammers and board these are; SOUND: one of lane/keel/beersheba-sound (#1247), with `make native` done
set -eu
WHAT=${3:-minuet}; here=$(cd "$(dirname "$0")" && pwd); HANDS=$(cd "$1" && pwd); WAVES=$(cd "$2" && pwd); W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
mkdir -p "$W/lib"; (cd "$HANDS"; cp -r --parents research/*/lib research/*/sources.sh "$W/"); mkdir -p "$W/research/keel-studio"; cp "$here/lib/minuet.cap" "$here/lib/voice.cap" "$here/lib/calls.cap" "$here/programs/minuet_sound.cap" "$here/programs/lesson_sound.cap" "$W/research/keel-studio/"
cp -r "$WAVES/lib/." "$W/lib/"; [ ! -d "$HANDS/lib/science" ] || cp -rn "$HANDS/lib/science" "$W/lib/"
# This room is 12 by 8 by 4 metres, and it is heard from beside the class.
sed -i 's/numbers_("62 48 27")/numbers_("120 80 40")/;s/numbers_("282 340 135")/numbers_("742 560 160")/;s/numbers_("298 340 135")/numbers_("758 560 160")/' "$W/research/keel-hands/lib/room.cap"
cd "$W"; N=research/keel-hands; . "$N/sources.sh"
MORE="research/keel-studio/minuet_sound.cap"; LAST=""; NAME=minuet
case "$WHAT" in barre) LAST=0;; floor) LAST=1;; esac
if [ -n "$LAST" ]; then MORE="research/keel-studio/voice.cap research/keel-studio/calls.cap research/keel-studio/lesson_sound.cap"; NAME=lesson-$WHAT; fi
"$WAVES/build/capstanc-native" build --strict --release --root . -o m.c $SOUND research/keel-studio/minuet.cap $MORE
gcc -O3 -march=native -fwrapv -w -I"$WAVES/runtime" -o m m.c -lm -lpthread
cp "$here/sample/learnt.txt" .; python3 -I -S "$WAVES/bin/capstan-launch" ./m m.wav learnt.txt $LAST; cp m.wav "$here/sample/$NAME.wav"
