#!/bin/sh
# A stretch of the rally in Rod Laver Arena, filmed. Makes both players, the umpire and the ball crew once, carries them through it, then takes every frame.
#   research/keel-athletes/tennis/programs/film.sh OUT.rgb FROM MANY RATE CAMERA W H SAMPLES [THRIFT [MINUTES [WORKERS]]]          after check.sh, which builds what it needs
# FROM: ms from the first movement of the serve; MANY frames at RATE a second. OUT.rgb is the frames one after another, three bytes a pixel; anything that knows W, H and RATE can make a film of it, such as
#   ffmpeg -f rawvideo -pix_fmt rgb24 -s WxH -r RATE -i OUT.rgb -pix_fmt yuv420p film.mp4
# BUILD is where the programs are, PLAYERS a folder to keep everybody in and to use again if the same film is taken larger.
set -eu
[ $# -ge 8 ] || { sed -n 2,6p "$0"; exit 2; }
build=${BUILD:-$(cd "$(dirname "$0")/../build" && pwd)}; out=$1 from=$2 many=$3 rate=$4 camera=$5 w=$6 h=$7 samples=$8 thrift=${9:-4} minutes=${10:-1200} workers=${11:-2}; every=$((1000000/rate))
part=$(mktemp -d); trap 'rm -rf "$part"' EXIT INT TERM; players=${PLAYERS:-$part}; mkdir -p "$players"
number() { od -An -tu"$2" -j"$1" -N"$2" "$3" | tr -d ' '; }
# Parts what programs/figure wrote into a file for each frame: the length of each is in its own first bytes, but for the room it takes, at its end.
apart() { i=0; at=0; while [ "$i" -lt "$many" ]; do n=$(number $((at+4)) 4 "$1.all"); t=$(number $((at+8)) 4 "$1.all"); size=$((12+n*20+t*9)); pills=$(number $((at+size)) 1 "$1.all"); size=$((size+1+pills*20)); tail -c +$((at+1)) "$1.all" | head -c "$size" > "$1.$i"; at=$((at+size)); i=$((i+1)); done; [ "$at" -eq "$(wc -c < "$1.all")" ]; rm "$1.all"; }
if [ ! -s "$players/b.$((many-1))" ]; then
    pids=; for who in 0:a 1:b; do ( "$build/acting" "${who%:*}" "$from" "$every" "$many" > "$players/${who#*:}.txt" && ( cd "$players" && exec "$build/figure" "${who#*:}.txt" 2500 12 "$many" > "${who#*:}.all" ) && apart "$players/${who#*:}" ) & pids="$pids $!"; done; for p in $pids; do wait "$p"; done
fi
# The umpire and the ball crew, who watch the ball and, after the point, fetch it: made and parted in the same way, two at a time.
for i in 0 2 4 6; do
    pids=; for k in "$i" $((i+1)); do [ "$k" -lt 7 ] && [ ! -s "$players/c$k.$((many-1))" ] || continue; ( "$build/crew" "$k" "$from" "$every" "$many" > "$players/c$k.txt" && ( cd "$players" && exec "$build/figure" "c$k.txt" 2500 12 "$many" > "c$k.all" ) && apart "$players/c$k" ) & pids="$pids $!"; done; for p in $pids; do wait "$p"; done
done
"$build/crew" "$from" "$every" "$many" > "$part/places"
"$build/acting" "$from" "$every" "$many" 0 0 > "$part/players"
# The crowd is Keel sport's twelve, made once and kept there; making them takes a quarter of an hour. CROWD names another folder to keep them in.
seats=${CROWD:-$(cd "$(dirname "$0")/../../../keel-sport" && pwd)/build/figures}; "$(dirname "$0")/../../../keel-sport/programs/crowd.sh" "$seats"; cp "$seats"/crowd_*.kfn "$players/"
free=$(awk '/^MemAvailable/{print int($2*70/100)}' /proc/meminfo 2>/dev/null || echo 8000000); CAPSTAN_MAX_HEAP=${CAPSTAN_MAX_HEAP:-$((free/workers*1024))}; export CAPSTAN_MAX_HEAP
# Thirty-six frames to a program: each has the whole arena to raise and draw once first.
i=0; while [ "$i" -lt "$many" ]; do echo "$i"; i=$((i+36)); done > "$part/starts"
export build part players from many every camera w h samples thrift minutes
xargs -P "$workers" -n 1 sh -c 'i=$1; end=$((i+36)); [ "$end" -le "$many" ] || end=$many; name=$(printf "strip%05d" "$i"); set --
while [ "$i" -lt "$end" ]; do ms=$((from+every*i/1000)); set -- "$@" "a.$i" $(sed -n "$((i+1))p" "$part/players" | cut -d" " -f1-4) "b.$i" $(sed -n "$((i+1))p" "$part/players" | cut -d" " -f5-8); k=0; for v in $(sed -n "$((i+1))p" "$part/places"); do [ $((k%4)) -ne 0 ] || set -- "$@" "c$((k/4)).$i"; set -- "$@" "$v"; k=$((k+1)); done; set -- "$@" $("$build/crew" "$ms"); i=$((i+1)); done
cd "$players" && "$build/arena_film" "$camera" "$w" "$h" "$samples" "$thrift" "$minutes" 0 9 "$@" > "$part/$name"' film < "$part/starts"
cat "$part"/strip* > "$out"; [ "$(wc -c < "$out")" -eq $((w*h*3*many)) ] || { echo "a frame is missing" >&2; exit 1; }
