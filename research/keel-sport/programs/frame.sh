#!/bin/sh
# One picture by all the machine's processors: strips of it, each traced by a program of its own, put together by ffmpeg as whatever OUT ends in.
#   research/keel-sport/programs/frame.sh OUT.png VENUE CAMERA W H SAMPLES [THRIFT [WORKERS [GOAL WHOSE [MINUTES]]]]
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
i=0; pids=; mine=$(($$*100))
while [ "$i" -lt "$workers" ]; do
    "$photo" $((mine+i)) "$venue" "$camera" "$w" "$h" "$samples" "$thrift" $((h*i/workers)) $((h*(i+1)/workers)) ${9:-} ${10:-} ${11:-} & pids="$pids $!"; i=$((i+1))
done
for p in $pids; do wait "$p"; done
# The strips are laid one under another.
set --; how=; i=0; while [ "$i" -lt "$workers" ]; do f=picture_$((mine+i))_0000.png; [ -s "$f" ] || { echo "a strip is missing" >&2; exit 1; }; mv "$f" "$part/$i.png"; set -- "$@" -i "$part/$i.png"; how="$how[$i]"; i=$((i+1)); done
if [ "$workers" -gt 1 ]; then how="${how}vstack=inputs=$workers"; else how=null; fi
ffmpeg -loglevel error -y "$@" -filter_complex "$how" -frames:v 1 "$out"
