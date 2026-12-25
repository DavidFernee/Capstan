#!/bin/sh
# A moment of the rally in Rod Laver Arena: dresses and poses both players, the ball, the umpire and the ball crew, stands them on the court, and takes the picture.
#   research/keel-athletes/tennis/programs/moment.sh OUT.ppm MS CAMERA W H SAMPLES [THRIFT [MINUTES [WORKERS]]]          after check.sh, which builds what it needs
# MS from the first movement of the serve; CAMERA 0 to 7; CREW as in film.sh; MINUTES past midnight by the sun, 1140 and later under lamps. A worker holds the whole arena, 6 to 9 GB of it and 12 from camera 0, which wants CAPSTAN_MAX_HEAP=13300000000, so there is one unless more are asked for.
set -eu
[ $# -ge 6 ] || { sed -n 2,4p "$0"; exit 2; }
build=${BUILD:-$(cd "$(dirname "$0")/../build" && pwd)}; out=$1 ms=$2 camera=$3 w=$4 h=$5 samples=$6 thrift=${7:-4} minutes=${8:-1200} workers=${9:-1}
part=$(mktemp -d); trap 'rm -rf "$part"' EXIT INT TERM
"$build/figure" 0 "$ms" 1 2000 10 > "$part/a.kfg" & one=$!
"$build/figure" 1 "$ms" 0 2000 10 > "$part/b.kfg" & two=$!
# The umpire and the ball crew keep still, so they are made once; CREW is a folder to keep them in and to use again.
crew=${CREW:-$part}; mkdir -p "$crew"; i=0; while [ "$i" -lt 7 ]; do echo "$i"; i=$((i+1)); done | build=$build crew=$crew xargs -P 2 -n 1 sh -c '[ -s "$crew/c$1.kfg" ] || { "$build/crew" "$1" 2500 12 > "$crew/c$1.new" && mv "$crew/c$1.new" "$crew/c$1.kfg"; }' crew
# The crowd is Keel sport's twelve, made once and kept there; making them takes a quarter of an hour. CROWD names another folder to keep them in.
seats=${CROWD:-$(cd "$(dirname "$0")/../../../keel-sport" && pwd)/build/figures}; "$(dirname "$0")/../../../keel-sport/programs/crowd.sh" "$seats"; cp "$seats"/crowd_*.kfn "$part/"
wait "$one"; wait "$two"; a=$("$build/figure" 0 "$ms"); b=$("$build/figure" 1 "$ms")
others=; for i in 0 1 2 3 4 5 6; do [ "$crew" = "$part" ] || cp "$crew/c$i.kfg" "$part/"; others="$others c$i.kfg $("$build/crew" "$i")"; done
# Each worker is told how much it may use before it tidies up, or a fine picture outgrows the computer.
free=$(awk '/^MemAvailable/{print int($2*70/100)}' /proc/meminfo 2>/dev/null || echo 8000000); CAPSTAN_MAX_HEAP=${CAPSTAN_MAX_HEAP:-$((free/workers*1024))}; export CAPSTAN_MAX_HEAP
i=0; pids=
while [ "$i" -lt "$workers" ]; do
    (cd "$part" && exec "$build/arena_photo" "$camera" "$w" "$h" "$samples" "$thrift" $((h*i/workers)) $((h*(i+1)/workers)) "$minutes" a.kfg $a b.kfg $b $others > "strip$(printf %03d "$i")") & pids="$pids $!"; i=$((i+1))
done
for p in $pids; do wait "$p"; done
{ printf 'P6\n%s %s\n255\n' "$w" "$h"; cat "$part"/strip*; } > "$out"
