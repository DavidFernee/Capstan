#!/bin/sh
# Draws Keel cricket's two films, a few frames at a time side by side, and joins them if ffmpeg is there.
#   research/keel-athletes/cricket/film.sh stumps|clean OUT          after check.sh. `stumps` takes about half an hour on four cores, `clean` some hours
set -eu
what=$1; mkdir -p "$2"; out=$(cd "$2" && pwd); cd "$(dirname "$0")"; b=$PWD/build; cd "$out"
if [ "$what" = stumps ]; then
    seq 0 5 149 | xargs -P 4 -I{} sh -c "'$b/stumps' 20 {} \$(( {} + 4 )) 2000 16 800"
    ! command -v ffmpeg >/dev/null || ffmpeg -loglevel error -y -framerate 25 -start_number 10000 -i stumps_%d.png -c:v libx264 -crf 17 -pix_fmt yuv420p stumps.mp4
else                                                           # the bowler from the off side, then the batter and the wicket, at half speed
    { seq 960 4 1007 | sed 's/^/2 /'; seq 1010 4 1041 | sed 's/^/1 /'; } | xargs -P 4 -L 1 sh -c "'$b/clean' \$0 \$1 \$(( \$1 + 3 )) 20000 16 960 1000"
fi
