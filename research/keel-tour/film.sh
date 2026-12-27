#!/bin/sh
# One shot as a film, 25 pictures a second, by as many of the machine's processors as it has memory for, at 4.3 GB each: each makes a stretch of its own.   research/keel-tour/film.sh OUT.mp4 SEED SHOT W H SAMPLES FROM TO
#   started in the folder that holds climb.land and the rest. FROM and TO count pictures. BIN is where the programs are. A stretch already whole in PARTS is kept, so a film that was stopped carries on.
set -eu
out=$1 seed=$2 shot=$3 w=$4 h=$5 many=$6 from=$7 to=$8; tour=$(cd "$(dirname "$0")" && pwd); bin=${BIN:-$tour/build}; cpus=$(getconf _NPROCESSORS_ONLN); free=$(awk '/^MemAvailable/{print int($2/4300000)}' /proc/meminfo 2>/dev/null || echo 2); [ "$free" -ge 1 ] || free=1; [ "$free" -le "$cpus" ] || free=$cpus
n=${WORKERS:-$free}; parts=${PARTS:-$out.parts}; mkdir -p "$parts"; export CAPSTAN_MAX_HEAP="${CAPSTAN_MAX_HEAP:-4300000000}"; pids=; i=0; bad=0
while [ "$i" -lt "$n" ]; do a=$((from+(to-from)*i/n)); b=$((from+(to-from)*(i+1)/n)); p="$parts/$(printf %05d "$a")-$b"; [ -f "$p.rgb" ] || { ( "$bin/tour_film" "$seed" "$shot" "$w" "$h" "$many" "$a" "$b" 1 > "$p.part" && mv "$p.part" "$p.rgb" ) & pids="$pids $!"; }; i=$((i+1)); done
for p in $pids; do wait "$p" || bad=1; done
[ "$bad" = 0 ] || { echo "a stretch of the film failed" >&2; exit 1; }
cat "$parts"/*.rgb | ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s "${w}x$h" -r 25 -i - -c:v libx264 -crf 17 -preset slow -pix_fmt yuv420p -movflags +faststart "$out"; rm -rf "$parts"
