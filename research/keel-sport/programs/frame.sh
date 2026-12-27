#!/bin/sh
# One picture by all the machine's processors: strips of it, each traced by a program of its own, put together as a PPM.
#   research/keel-sport/programs/frame.sh OUT.ppm VENUE CAMERA W H SAMPLES [THRIFT [WORKERS [GOAL WHOSE [MINUTES]]]]
set -eu
[ $# -ge 6 ] || { sed -n 2,4p "$0"; exit 2; }
out=$1 venue=$2 camera=$3 w=$4 h=$5 samples=$6 thrift=${7:-0}
workers=${8:-$(getconf _NPROCESSORS_ONLN)}
photo=${VENUE_PHOTO:-$(dirname "$0")/../build/venue_photo}
here=$(cd "$(dirname "$0")/.." && pwd)
case $out in /*) ;; *) out=$PWD/$out;; esac
case $photo in /*) ;; *) photo=$PWD/$photo;; esac
"$here/programs/crowd.sh"; cd "$here/build/figures"
part=$(mktemp -d); trap 'rm -rf "$part"' EXIT INT TERM
i=0; pids=
while [ "$i" -lt "$workers" ]; do
    "$photo" "$venue" "$camera" "$w" "$h" "$samples" "$thrift" $((h*i/workers)) $((h*(i+1)/workers)) ${9:-} ${10:-} ${11:-} > "$part/$(printf %04d "$i")" & pids="$pids $!"; i=$((i+1))
done
for p in $pids; do wait "$p"; done
{ printf 'P6\n%s %s\n255\n' "$w" "$h"; cat "$part"/0*; } > "$out"
[ "$(wc -c < "$out")" -eq $((w*h*3+$(printf 'P6\n%s %s\n255\n' "$w" "$h" | wc -c))) ] || { echo "a strip is missing" >&2; exit 1; }
