#!/bin/sh
# A moment of the rally in Rod Laver Arena: dresses and poses both players, the ball, the umpire and the ball crew, stands them on the court, and takes the picture.
#   research/keel-athletes/tennis/programs/moment.sh OUT.ppm MS CAMERA W H SAMPLES [THRIFT [MINUTES [WORKERS]]]          after check.sh, which builds what it needs
# MS from the first movement of the serve; CAMERA 0 to 8; MINUTES past midnight by the sun, 1140 and later under lamps. A worker holds the whole arena, 6 to 9 GB of it and 12 from camera 0, which wants CAPSTAN_MAX_HEAP=13300000000, so there is one unless more are asked for.
set -eu
[ $# -ge 6 ] || { sed -n 2,4p "$0"; exit 2; }
build=${BUILD:-$(cd "$(dirname "$0")/../build" && pwd)}; out=$1 ms=$2 camera=$3 w=$4 h=$5 samples=$6 thrift=${7:-4} minutes=${8:-1200} workers=${9:-1}
part=$(mktemp -d); trap 'rm -rf "$part"' EXIT INT TERM
ball=$("$build/crew" "$ms")
"$build/acting" "$ms" 0 1 0 0 > "$part/places"; read -r ax az af ag bx bz bf bg < "$part/places"; a="$ax $az $af $ag"; b="$bx $bz $bf $bg"; set -- $ball; bx=$(($1-ax)); by=$2; bz=$(($3-az))
"$build/acting" 2 0 "$ms" > "$part/a.txt"; "$build/acting" 2 1 "$ms" > "$part/b.txt"
( cd "$part" && exec "$build/figure" a.txt 2000 10 "$bx" "$by" "$bz" > a.kfg ) & one=$!
( cd "$part" && exec "$build/figure" b.txt 2000 10 > b.kfg ) & two=$!
# The umpire and the ball crew, who watch the ball and, after the point, fetch it.
i=0; while [ "$i" -lt 7 ]; do echo "$i"; i=$((i+1)); done | build=$build part=$part ms=$ms xargs -P 2 -n 1 sh -c '"$build/crew" "$1" "$ms" 17000 1 > "$part/c$1.txt"; cd "$part" && exec "$build/figure" "c$1.txt" 2500 12 > "c$1.kfg"' crew
# The crowd is Keel sport's twelve, made once and kept there; making them takes a quarter of an hour. CROWD names another folder to keep them in.
seats=${CROWD:-$(cd "$(dirname "$0")/../../../keel-sport" && pwd)/build/figures}; "$(dirname "$0")/../../../keel-sport/programs/crowd.sh" "$seats"; cp "$seats"/crowd_*.kfn "$part/"
wait "$one"; wait "$two"
set -- $("$build/crew" "$ms" 0 1); others=; for i in 0 1 2 3 4 5 6; do others="$others c$i.kfg $1 $2 $3 $4"; shift 4; done
# Each worker is told how much it may use before it tidies up, or a fine picture outgrows the computer.
free=$(awk '/^MemAvailable/{print int($2*70/100)}' /proc/meminfo 2>/dev/null || echo 8000000); CAPSTAN_MAX_HEAP=${CAPSTAN_MAX_HEAP:-$((free/workers*1024))}; export CAPSTAN_MAX_HEAP
i=0; pids=
while [ "$i" -lt "$workers" ]; do
    (cd "$part" && exec "$build/arena_photo" "$camera" "$w" "$h" "$samples" "$thrift" $((h*i/workers)) $((h*(i+1)/workers)) "$minutes" a.kfg $a b.kfg $b $others > "strip$(printf %03d "$i")") & pids="$pids $!"; i=$((i+1))
done
for p in $pids; do wait "$p"; done
{ printf 'P6\n%s %s\n255\n' "$w" "$h"; cat "$part"/strip*; } > "$out"
