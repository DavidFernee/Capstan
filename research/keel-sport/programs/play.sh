#!/bin/sh
# A film of several players moving at once on the Melbourne Cricket Ground, from a file in plays/moving, joined by ffmpeg at 25 pictures a second.
#   research/keel-sport/programs/play.sh PLAY OUT.mp4 W H SAMPLES PLATE [WORKERS]          PLAY: ruck, tackle or passage; the rest as programs/film.sh has it
# A play may be several shots, one cut to after another: each begins at its `view`, and has its own `times` and its own players. SHOT draws one of them by itself.
# FROM and MANY, and VIEW (X Y Z AX AY AZ ACROSS), may be set. EVERY too: 40 ms from one picture to the next is as it happens, 20 is half speed. MOVER and PLAY_PHOTO name the two built programs.
set -eu
[ $# -ge 6 ] || { sed -n 2,6p "$0"; exit 2; }
here=$(cd "$(dirname "$0")/.." && pwd); play=$here/plays/moving/$1.txt out=$2 w=$3 h=$4 samples=$5 plate=$6; [ -s "$play" ] || { echo "no such play: $1" >&2; exit 2; }
case $out in /*) ;; *) out=$PWD/$out;; esac
free=$(awk '/^MemAvailable/{print int($2*85/100)}' /proc/meminfo 2>/dev/null || echo 8000000); room=$((free/6500000)); [ "$room" -ge 1 ] || room=1
cpus=$(getconf _NPROCESSORS_ONLN); [ "$room" -le "$cpus" ] || room=$cpus; workers=${7:-$room}
mover=${MOVER:-$here/build/mover}; photo=${PLAY_PHOTO:-$here/build/play_photo}; takes=$here/../keel-athletes/football/takes
shots=$(awk '$1=="view"{n++}END{print n+0}' "$play"); one=${SHOT:-}; [ "$shots" -ge 1 ] || { echo "no view in $play" >&2; exit 2; }; [ "$shots" -eq 1 ] || [ -n "$one" ] || [ -z "${FROM:-}${MANY:-}${VIEW:-}" ] || { echo "FROM, MANY and VIEW are for one shot: say which with SHOT" >&2; exit 2; }
"$here/programs/crowd.sh"; figures=$here/build/figures; cd "$figures"; stamp=$(cksum < "$mover" | cut -d' ' -f1); part=$(mktemp -d); trap 'rm -rf "$part"' EXIT INT TERM; every=40; all=0
shot=1; while [ "$shot" -le "$shots" ]; do if [ -n "$one" ] && [ "$one" -ne "$shot" ]; then shot=$((shot+1)); continue; fi
lines=$(sed 's/#.*//' "$play" | awk -v n="$shot" '$1=="view"{k++}k==n'); rows=$(echo "$lines" | awk 'NF==12'); set -- $(echo "$lines" | awk '$1=="view"{$1="";print}'); minutes=$8; view=${VIEW:-$1 $2 $3 $4 $5 $6 $7}
set -- $(echo "$lines" | awk '$1=="times"{$1="";print}'); from=${FROM:-$1} every=${EVERY:-$2} many=${MANY:-$3}
# Everybody is made once, as many at a time as there are processors; each is kept, by what she does and how finely.
# Two in contact are told of each other, so that neither goes into the other.
echo "$rows" | while read -r side who move coarse few before after rest; do f=${stamp}_${side}_${who}_${move}_${every}_${coarse}_${few}_${before}_${after}.kfm; other=
    if [ "$move" -ge 200 ] && [ "$move" -lt 10000 ]; then other=$(echo "$rows" | awk -v m="$move" '$3==m+100||($3==m-100&&m>=300){print $1,$2;exit}'); fi; [ -s "$f" ] || echo "$f $side $who $move $every $coarse $few $before $after${other:+ $other}"; done |
( cd "$takes"; export mover figures; xargs -r -P "$cpus" -L 1 sh -c 'f=$figures/$1; shift; "$mover" "$@" > "$f.part" && mv "$f.part" "$f"' make )
them=$(echo "$rows" | while read -r side who move coarse few before after x z turn met has; do echo "${stamp}_${side}_${who}_${move}_${every}_${coarse}_${few}_${before}_${after}.kfm $x $z $turn $met $has"; done)
pids=; i=0
while [ "$i" -lt "$workers" ]; do a=$((many*i/workers)); b=$((many*(i+1)/workers))
    CAPSTAN_MAX_HEAP=${CAPSTAN_MAX_HEAP:-$((free/workers*1024))} "$photo" 0 $view "$w" "$h" "$samples" "$plate" "$minutes" $((from+a*every)) "$every" $((b-a)) $them > "$part/$(printf %02d%04d "$shot" "$i")" & pids="$pids $!"; i=$((i+1))
done
for p in $pids; do wait "$p"; done; all=$((all+many)); shot=$((shot+1))
done
[ "$(cat "$part"/0* | wc -c)" -eq $((w*h*3*all)) ] || { echo "some pictures are missing" >&2; exit 1; }
cat "$part"/0* | ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s "${w}x$h" -r 25 -i - -c:v libx264 -crf 17 -pix_fmt yuv420p -movflags +faststart "$out"
