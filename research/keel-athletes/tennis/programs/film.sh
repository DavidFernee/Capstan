#!/bin/sh
# A stretch of the rally in Rod Laver Arena, filmed. Makes both players, the umpire and the ball crew once, carries the players through it, then takes every frame.
#   research/keel-athletes/tennis/programs/film.sh OUT.rgb FROM MANY RATE CAMERA W H SAMPLES [THRIFT [MINUTES [WORKERS]]]          after check.sh, which builds what it needs
# FROM: ms from the first movement of the serve; MANY frames at RATE a second. OUT.rgb is the frames one after another, three bytes a pixel; anything that knows W, H and RATE can make a film of it, such as
#   ffmpeg -f rawvideo -pix_fmt rgb24 -s WxH -r RATE -i OUT.rgb -pix_fmt yuv420p film.mp4
# BUILD is where the programs are, CREW a folder for those who keep still, PLAYERS a folder to keep the players in and to use again if the same film is taken larger.
set -eu
[ $# -ge 8 ] || { sed -n 2,6p "$0"; exit 2; }
build=${BUILD:-$(cd "$(dirname "$0")/../build" && pwd)}; out=$1 from=$2 many=$3 rate=$4 camera=$5 w=$6 h=$7 samples=$8 thrift=${9:-4} minutes=${10:-1200} workers=${11:-2}; every=$((1000000/rate))
part=$(mktemp -d); trap 'rm -rf "$part"' EXIT INT TERM; players=${PLAYERS:-$part}; mkdir -p "$players"
number() { od -An -tu"$2" -j"$1" -N"$2" "$3" | tr -d ' '; }
# Parts what programs/figure wrote into a file for each frame: the length of each is in its own first bytes, but for the room it takes, at its end.
apart() { i=0; at=0; while [ "$i" -lt "$many" ]; do n=$(number $((at+4)) 4 "$1.all"); t=$(number $((at+8)) 4 "$1.all"); size=$((12+n*20+t*9)); pills=$(number $((at+size)) 1 "$1.all"); size=$((size+1+pills*20)); tail -c +$((at+1)) "$1.all" | head -c "$size" > "$1.$i"; at=$((at+size)); i=$((i+1)); done; [ "$at" -eq "$(wc -c < "$1.all")" ]; rm "$1.all"; }
if [ ! -s "$players/b.$((many-1))" ]; then
    pids=; for who in 0:a 1:b; do ( "$build/figure" "${who%:*}" "$from" "$every" "$many" 2500 12 > "$players/${who#*:}.all" && apart "$players/${who#*:}" ) & pids="$pids $!"; done; for p in $pids; do wait "$p"; done
fi
# The umpire and the ball crew keep still, so they are made once; CREW is a folder to keep them in and to use again.
crew=${CREW:-$part}; mkdir -p "$crew"; i=0; while [ "$i" -lt 7 ]; do echo "$i"; i=$((i+1)); done | build=$build crew=$crew xargs -P 2 -n 1 sh -c '[ -s "$crew/c$1.kfg" ] || { "$build/crew" "$1" 2500 12 > "$crew/c$1.new" && mv "$crew/c$1.new" "$crew/c$1.kfg"; }' crew
others=; for i in 0 1 2 3 4 5 6; do [ "$crew/c$i.kfg" -ef "$players/c$i.kfg" ] || cp "$crew/c$i.kfg" "$players/"; others="$others c$i.kfg $("$build/crew" "$i")"; done
# The crowd is Keel sport's twelve, made once and kept there; making them takes a quarter of an hour. CROWD names another folder to keep them in.
seats=${CROWD:-$(cd "$(dirname "$0")/../../../keel-sport" && pwd)/build/figures}; "$(dirname "$0")/../../../keel-sport/programs/crowd.sh" "$seats"; cp "$seats"/crowd_*.kfn "$players/"
free=$(awk '/^MemAvailable/{print int($2*80/100)}' /proc/meminfo 2>/dev/null || echo 8000000); CAPSTAN_MAX_HEAP=${CAPSTAN_MAX_HEAP:-$((free/workers*1024))}; export CAPSTAN_MAX_HEAP
# Fifteen frames to a program: each has the whole arena to raise first, but one that fails loses only its own.
i=0; while [ "$i" -lt "$many" ]; do echo "$i"; i=$((i+15)); done > "$part/starts"
export others build part players from many every camera w h samples thrift minutes
xargs -P "$workers" -n 1 sh -c 'i=$1; end=$((i+15)); [ "$end" -le "$many" ] || end=$many; name=$(printf "strip%05d" "$i"); set --
while [ "$i" -lt "$end" ]; do ms=$((from+every*i/1000)); set -- "$@" "a.$i" $("$build/figure" 0 "$ms") "b.$i" $("$build/figure" 1 "$ms") $("$build/figure" "$ms"); i=$((i+1)); done
cd "$players" && "$build/arena_film" "$camera" "$w" "$h" "$samples" "$thrift" "$minutes" 7 $others "$@" > "$part/$name"' film < "$part/starts"
cat "$part"/strip* > "$out"; [ "$(wc -c < "$out")" -eq $((w*h*3*many)) ] || { echo "a frame is missing" >&2; exit 1; }
