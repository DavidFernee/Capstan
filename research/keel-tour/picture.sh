#!/bin/sh
# One picture by as many of the machine's processors as it has memory for, at 4.3 GB each: strips of it, each traced by a program of its own.   research/keel-tour/picture.sh OUT.png W H PROGRAM ARGUMENTS... @ MORE...
#   started in the folder that holds climb.land and the rest. The program is given the arguments, then the rows FROM and TO where @ stands.
set -eu
out=$1 w=$2 h=$3; shift 3; cpus=$(getconf _NPROCESSORS_ONLN); free=$(awk '/^MemAvailable/{print int($2/4300000)}' /proc/meminfo 2>/dev/null || echo 2); [ "$free" -ge 1 ] || free=1; [ "$free" -le "$cpus" ] || free=$cpus; n=${WORKERS:-$free}; part=$(mktemp -d); trap 'rm -rf "$part"' EXIT INT TERM; pids=; i=0
export CAPSTAN_MAX_HEAP="${CAPSTAN_MAX_HEAP:-4300000000}"
while [ "$i" -lt "$n" ]; do ( a=; for v in "$@"; do if [ "$v" = @ ]; then a="$a $((h*i/n)) $((h*(i+1)/n))"; else a="$a $v"; fi; done; exec $a > "$part/$(printf %04d "$i")" ) & pids="$pids $!"; i=$((i+1)); done
for p in $pids; do wait "$p"; done
cat "$part"/0* | ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s "${w}x$h" -i - "$out"
