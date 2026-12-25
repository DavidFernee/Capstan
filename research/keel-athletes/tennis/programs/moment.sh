#!/bin/sh
# A moment of the rally in Rod Laver Arena: dresses and poses both players and the ball, stands them on the court, and takes the picture.
#   research/keel-athletes/tennis/programs/moment.sh OUT.ppm MS CAMERA W H SAMPLES [THRIFT [MINUTES [WORKERS]]]          after check.sh, which builds what it needs
# MS from the first movement of the serve; CAMERA 0 to 6; MINUTES past midnight by the sun, 1140 and later under lamps. A worker holds the whole arena, 3 to 6 GB of it.
set -eu
[ $# -ge 6 ] || { sed -n 2,4p "$0"; exit 2; }
build=${BUILD:-$(cd "$(dirname "$0")/../build" && pwd)}; out=$1 ms=$2 camera=$3 w=$4 h=$5 samples=$6 thrift=${7:-4} minutes=${8:-1200} workers=${9:-2}
part=$(mktemp -d); trap 'rm -rf "$part"' EXIT INT TERM
"$build/figure" 0 "$ms" 1 2000 10 > "$part/a.kfg" & one=$!
"$build/figure" 1 "$ms" 0 2000 10 > "$part/b.kfg" & two=$!
wait "$one"; wait "$two"; a=$("$build/figure" 0 "$ms"); b=$("$build/figure" 1 "$ms")
# Each worker is told how much it may use before it tidies up, or a fine picture outgrows the computer.
free=$(awk '/^MemAvailable/{print int($2*80/100)}' /proc/meminfo 2>/dev/null || echo 8000000); CAPSTAN_MAX_HEAP=${CAPSTAN_MAX_HEAP:-$((free/workers*1024))}; export CAPSTAN_MAX_HEAP
i=0; pids=
while [ "$i" -lt "$workers" ]; do
    (cd "$part" && exec "$build/arena_photo" "$camera" "$w" "$h" "$samples" "$thrift" $((h*i/workers)) $((h*(i+1)/workers)) "$minutes" a.kfg $a b.kfg $b > "strip$(printf %03d "$i")") & pids="$pids $!"; i=$((i+1))
done
for p in $pids; do wait "$p"; done
{ printf 'P6\n%s %s\n255\n' "$w" "$h"; cat "$part"/strip*; } > "$out"
