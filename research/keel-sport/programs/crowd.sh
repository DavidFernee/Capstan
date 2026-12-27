#!/bin/sh
# Makes the twenty-four people who stand in for a crowd: two files for each, in a folder that every program here is then started in.
#   research/keel-sport/programs/crowd.sh [FOLDER [WORKERS]]          FOLDER: build/figures unless it is given. Those already there, made by the same program, are kept.
# crowd_0.kfn to crowd_23.kfn have what is seen from further off, and crowd_0_near.kfn to crowd_23_near.kfn, ten times as large, the finest detail, which is read only for whoever is beside the camera.
# WRITE_FAN names the built program, research/keel-athletes/crowd/programs/write.cap. Of every twelve seven are men, as near as so few can come to the 59 in a hundred who were counted; the last twelve wear hats.
# OUTFITS names a folder of clothes cut for them by research/keel-modern/programs/packed, outfit_900.kwn and so on by their numbers. Without it, or for whoever has no file there, a plain top and trousers.
set -eu
here=$(cd "$(dirname "$0")/.." && pwd); to=${1:-$here/build/figures}; write=${WRITE_FAN:-$here/../keel-athletes/build/write_fan}; mkdir -p "$to"; cd "$to"
free=$(awk '/^MemAvailable/{print int($2/5000000)}' /proc/meminfo 2>/dev/null || echo 2); cpus=$(getconf _NPROCESSORS_ONLN); [ "$free" -ge 1 ] || free=1; [ "$free" -le "$cpus" ] || free=$cpus
stamp=$(cksum < "$write" | cut -d' ' -f1); [ "$(cat crowd_stamp 2>/dev/null || true)" = "$stamp" ] || rm -f crowd_*.kfn; echo "$stamp" > crowd_stamp
export write CAPSTAN_MAX_HEAP="${CAPSTAN_MAX_HEAP:-5000000000}"
i=0; while [ "$i" -lt 24 ]; do woman=0; case $((i%12)) in 1|3|6|8|11) woman=1;; esac; echo "$i $((900+i*50)) $woman $((i/12))"; i=$((i+1)); done |
xargs -P "${2:-$free}" -L 1 sh -c 'f=crowd_$1.kfn; [ -s "$f" ] || { w=outfit_$2.kwn; if [ -n "${OUTFITS:-}" ] && [ -s "$OUTFITS/$w" ]; then cp "$OUTFITS/$w" "$w"; else rm -f "$w"; w=""; fi; "$write" "$2" "$3" "$4" $w > "$f.part" && awk -v near="crowd_$1_near.kfn" -v far="$f.far" "BEGIN{o=near}/^#/{o=far;next}{print > o}" "$f.part" && mv "$f.far" "$f" && rm "$f.part"; }' make
