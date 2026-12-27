#!/bin/sh
# Draws the bicycle, two riders and a film of a ride into research/keel-cycle/build/pictures, with what check.sh built. The film takes about an hour on four cores and needs ffmpeg.
#   research/keel-cycle/pictures.sh stills | film
set -eu
cd "$(dirname "$0")/build"; B=$PWD; mkdir -p pictures; cd pictures
case "${1:-stills}" in
stills) for v in 0 1 2 3 4 5; do mkdir -p "bike$v"; (cd "bike$v"; "$B/still" $v 1200 32) & [ $((v % 3)) = 2 ] && wait; done; wait
    for w in 2 3; do mkdir -p "rider$w"; (cd "rider$w"; "$B/ridden" $w 01234 300 1200 32 1000) & done; wait;;
film) mkdir -p film; cd film; "$B/ride" > ride.txt; for i in 0 1 2 3; do "$B/film" 4 $i 4 960 8 1400 & done; wait; ffmpeg -loglevel error -y -framerate 24 -i %d.png -c:v libx264 -pix_fmt yuv420p -crf 18 ride.mp4;;
esac
