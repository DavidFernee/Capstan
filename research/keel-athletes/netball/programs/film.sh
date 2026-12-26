#!/bin/sh
# The play in the arena, filmed, or one moment of it. Makes the four women once, carries them through it, then takes every frame.
#   research/keel-athletes/netball/programs/film.sh OUT.rgb FROM MANY EVERY CAMERA W H SAMPLES [THRIFT [MINUTES [WORKERS]]]          after check.sh, which builds what it needs
# FROM: ms from the beginning; MANY frames, EVERY so many ms. OUT.rgb is the frames one after another, three bytes a pixel; anything that knows W, H and the rate can make a film of it, such as
#   ffmpeg -f rawvideo -pix_fmt rgb24 -s WxH -r 25 -i OUT.rgb -pix_fmt yuv420p film.mp4
# With MANY 1 it is a still. BUILD is where the programs are, PLAYERS a folder to keep the women in and to use again for another camera.
set -eu
[ $# -ge 8 ] || { sed -n 2,7p "$0"; exit 2; }
build=${BUILD:-$(cd "$(dirname "$0")/../build" && pwd)}; out=$1 from=$2 many=$3 every=$4 camera=$5 w=$6 h=$7 samples=$8 thrift=${9:-4} minutes=${10:-1200} workers=${11:-1}
part=$(mktemp -d); trap 'rm -rf "$part"' EXIT INT TERM; players=${PLAYERS:-$part}; mkdir -p "$players"
number() { od -An -tu"$2" -j"$1" -N"$2" "$3" | tr -d ' '; }
# Parts what programs/figure wrote into a file for each frame: the length of each is in its own first bytes, but for the room it takes, at its end.
apart() { i=0; at=0; while [ "$i" -lt "$many" ]; do n=$(number $((at+4)) 4 "$1.all"); t=$(number $((at+8)) 4 "$1.all"); size=$((12+n*20+t*9)); pills=$(number $((at+size)) 1 "$1.all"); size=$((size+1+pills*20)); tail -c +$((at+1)) "$1.all" | head -c "$size" > "$1.$i"; at=$((at+size)); i=$((i+1)); done; [ "$at" -eq "$(wc -c < "$1.all")" ]; rm "$1.all"; }
coarse=3000 few=16; [ "$many" -gt 1 ] || { coarse=2000; few=10; }
# Two at a time: each takes 3 GB and more.
dress() { [ -s "$players/w$1.$((many-1))" ] && return; CAPSTAN_MAX_HEAP=4500000000 "$build/figure" "$1" "$from" "$every" "$many" "$coarse" "$few" > "$players/w$1.all"; apart "$players/w$1"; }
for i in 0 2; do dress "$i" & one=$!; dress $((i+1)) & two=$!; wait "$one"; wait "$two"; done
"$build/figure" places "$from" "$every" "$many" > "$part/places"
# The crowd is Keel sport's twelve, made once and kept there; making them takes a quarter of an hour. CROWD names another folder to keep them in.
seats=${CROWD:-$(cd "$(dirname "$0")/../../../keel-sport" && pwd)/build/figures}; "$(dirname "$0")/../../../keel-sport/programs/crowd.sh" "$seats"; cp "$seats"/crowd_*.kfn "$players/"
free=$(awk '/^MemAvailable/{print int($2*70/100)}' /proc/meminfo 2>/dev/null || echo 8000000); CAPSTAN_MAX_HEAP=${CAPSTAN_MAX_HEAP:-$((free/workers*1024))}; export CAPSTAN_MAX_HEAP
# Thirty-six frames to a program: each has the whole arena to raise and draw once first.
i=0; while [ "$i" -lt "$many" ]; do echo "$i"; i=$((i+36)); done > "$part/starts"
export build part players many camera w h samples thrift minutes
xargs -P "$workers" -n 1 sh -c 'i=$1; end=$((i+36)); [ "$end" -le "$many" ] || end=$many; name=$(printf "strip%05d" "$i"); set --
while [ "$i" -lt "$end" ]; do read -r ax az bx bz cx cz dx dz x y z roll <<L
$(sed -n "$((i+1))p" "$part/places")
L
set -- "$@" "w0.$i" "$ax" "$az" "w1.$i" "$bx" "$bz" "w2.$i" "$cx" "$cz" "w3.$i" "$dx" "$dz" "$x" "$y" "$z" "$roll"; i=$((i+1)); done
cd "$players" && "$build/arena_film" "$camera" "$w" "$h" "$samples" "$thrift" "$minutes" "$@" > "$part/$name"' film < "$part/starts"
cat "$part"/strip* > "$out"; [ "$(wc -c < "$out")" -eq $((w*h*3*many)) ] || { echo "a frame is missing" >&2; exit 1; }
