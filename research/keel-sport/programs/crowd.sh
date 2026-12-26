#!/bin/sh
# Makes the twelve people who stand in for a crowd: a file for each, crowd_0.kfn to crowd_11.kfn, in a folder that every program here is then started in.
#   research/keel-sport/programs/crowd.sh [FOLDER [WORKERS]]          FOLDER: build/figures unless it is given. Those already there, made by the same program, are kept.
# WRITE_FAN names the built program, research/keel-athletes/crowd/programs/write.cap. Of the twelve seven are men, as near as so few can come to the 59 in a hundred who were counted; the last six wear hats.
set -eu
here=$(cd "$(dirname "$0")/.." && pwd); to=${1:-$here/build/figures}; write=${WRITE_FAN:-$here/../keel-athletes/build/write_fan}; mkdir -p "$to"; cd "$to"
[ -s "$write" ] || { echo "crowd.sh: no program at $write: build it, or name it in WRITE_FAN" >&2; exit 1; }          # before anybody already made is thrown away
free=$(awk '/^MemAvailable/{print int($2/3500000)}' /proc/meminfo 2>/dev/null || echo 2); cpus=$(getconf _NPROCESSORS_ONLN); [ "$free" -ge 1 ] || free=1; [ "$free" -le "$cpus" ] || free=$cpus
stamp=$(cksum < "$write" | cut -d' ' -f1); [ "$(cat crowd_stamp 2>/dev/null || true)" = "$stamp" ] || rm -f crowd_*.kfn; echo "$stamp" > crowd_stamp
export write CAPSTAN_MAX_HEAP="${CAPSTAN_MAX_HEAP:-3400000000}"
i=0; while [ "$i" -lt 12 ]; do woman=0; case $i in 1|3|6|8|11) woman=1;; esac; echo "$i $((900+i*50)) $woman $((i/6))"; i=$((i+1)); done |
xargs -P "${2:-$free}" -L 1 sh -c 'f=crowd_$1.kfn; [ -s "$f" ] || { "$write" "$2" "$3" "$4" > "$f.part" && mv "$f.part" "$f"; }' make
