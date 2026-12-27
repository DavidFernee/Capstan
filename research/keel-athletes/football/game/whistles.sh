#!/bin/sh
# The umpires' whistles in a stretch of a match, to a wave file.      whistles.sh SEED FROM TO X Z OUT.wav      after check.sh has built whole_match and whistles
#   FROM, TO: ms of the match, a minute apart at most; X, Z: where the listener is, mm from the middle of the ground (0 -95000 is in the stand on one side).
set -eu
b="$(dirname "$0")/../../build"
"$b/whistles" "$2" "$3" "$4" "$5" $("$b/whole_match" "$1" 1 100 | awk -F, -v a="$2" -v z="$3" '$1=="T"&&$2>=a-1500&&$2<z&&($5==2||$5==3||($5>=10&&$5<=13)){print $2,$5,$8,$9}') | python3 -I "$b/../bytes_of.py" 2 | ffmpeg -loglevel error -y -f s16le -ar 48000 -ac 1 -i - "$6"
