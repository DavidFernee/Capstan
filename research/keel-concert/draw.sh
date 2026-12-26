#!/bin/sh
# Builds a program that draws or sounds the orchestra, through C, which makes the quicker one.
#   research/keel-concert/draw.sh NAME          after `make native`; NAME is hands_play, shapes_made, players_made, concert or orchestra_sound; README.md says in which order they are run
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-concert; mkdir -p "$N/build"; . "$N/sources.sh"
case $1 in
    hands_play | shapes_made) from="$PLAYING $N/programs/$1.cap" ;;
    players_made) from="$PLAYERS $N/programs/$1.cap" ;;
    concert) from="$SEATED $N/programs/$1.cap" ;;
    orchestra_sound) from="$HEARD $N/sound/$1.cap" ;;
    *) echo "no such program: $1"; exit 2 ;;
esac
build/capstanc-native build --strict --release --root . -o "$N/build/$1.c" $from
gcc -static-pie -fPIE -O2 -w -Iruntime -o "$N/build/$1" "$N/build/$1.c" -lm -lpthread
