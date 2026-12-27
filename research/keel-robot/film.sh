#!/bin/sh
# Draws the robot hand with Keel's own renderer, one PNG a frame at 24 frames a second, into build/frames.
#   research/keel-robot/film.sh SCENE [W H FIRST LAST]     after `make native`; scene 0 is the study (290 frames), 1 the post in the way (130); 2 and 3 the same with two hands
# A frame takes about three seconds. Run several ranges at once to go faster.
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-robot; mkdir -p "$N/build/frames"
. "$N/sources.sh"
drawing; N=research/keel-robot
files=""; for f in $DRAWING_ONLY research/keel-physics/lib/show.cap $ROBOT "$N/programs/film.cap"; do
    case " $files " in *" $f "*) ;; *) files="$files $f";; esac
done
film="$N/build/film.$$"; trap 'rm -f "$film"' EXIT
build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$film" $files; chmod 700 "$film"
"$film" "${1:-0}" "${2:-960}" "${3:-540}" "${4:-0}" "${5:-290}"
