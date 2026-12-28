#!/bin/sh
# A moment of a match: dresses and poses everybody on a list with Keel's athletes, then takes the picture with this library, on all the machine's processors.
#   research/keel-sport/programs/match.sh LIST OUT.png W H SAMPLES [THRIFT [WORKERS]]
# LIST has a line that begins `view` and then VENUE X Y Z AX AY AZ ACROSS MINUTES (programs/match_photo.cap says what each is), and a line for each player:
#   SIDE WHO MOVE MS BALL COARSE FEW X Z TURN        the first seven as research/keel-athletes/football/match/figure.cap takes them. From a # on is a remark.
# A player made once is kept in build/figures and used again. FIGURE and MATCH_PHOTO name the two built programs.
set -eu
[ $# -ge 5 ] || { sed -n 2,6p "$0"; exit 2; }
here=$(cd "$(dirname "$0")/.." && pwd); list=$1 out=$2 w=$3 h=$4 samples=$5 thrift=${6:-60}
case $out in /*) ;; *) out=$PWD/$out;; esac
# Each worker holds the whole ground, 2 to 3 GB of it with a dozen players, and is told how much more it may use before it tidies up: as many workers as there is room for.
free=$(awk '/^MemAvailable/{print int($2*85/100)}' /proc/meminfo 2>/dev/null || echo 8000000); cpus=$(getconf _NPROCESSORS_ONLN)
room=$((free/5500000)); [ "$room" -ge 1 ] || room=1; [ "$room" -le "$cpus" ] || room=$cpus
workers=${7:-$room}; heap=$((free/workers*1024))
figure=${FIGURE:-$here/../keel-athletes/build/figure}; photo=${MATCH_PHOTO:-$here/build/match_photo}
"$here/programs/crowd.sh"; part=$(mktemp -d); trap 'rm -rf "$part"' EXIT INT TERM
export takes=$here/../keel-athletes/football/takes
stamp=$(cat "$figure" "$takes"/*.csv | cksum | cut -d' ' -f1)
sed 's/#.*//' "$list" | grep -v '^ *$' > "$part/list"
cd "$here/build/figures"
grep -v '^view' "$part/list" | while read -r side who move ms ball coarse few x z turn; do echo "$side $who $move $ms $ball $coarse $few"; done | sort -u > "$part/wanted"
export figure stamp
export figures=$here/build/figures
xargs -r -P "$cpus" -L 1 sh -c 'cd "$takes"; f=$figures/$(echo "$stamp $*" | tr " " _).kfg; [ -s "$f" ] || { "$figure" "$@" > "$f.$$" && mv "$f.$$" "$f"; }' make < "$part/wanted"
people=$(grep -v '^view' "$part/list" | while read -r side who move ms ball coarse few x z turn; do echo "${stamp}_${side}_${who}_${move}_${ms}_${ball}_${coarse}_${few}.kfg $x $z $turn"; done)
view=$(grep '^view' "$part/list" | head -1 | sed 's/^view *//'); minutes=${view##* }; view=${view% *}
i=0; pids=; mine=$(($$*100))
while [ "$i" -lt "$workers" ]; do
    CAPSTAN_MAX_HEAP=${CAPSTAN_MAX_HEAP:-$heap} "$photo" $((mine+i)) $view "$w" "$h" "$samples" "$thrift" $((h*i/workers)) $((h*(i+1)/workers)) "$minutes" $people & pids="$pids $!"; i=$((i+1))
done
for p in $pids; do wait "$p"; done
# The strips are laid one under another.
set --; how=; i=0; while [ "$i" -lt "$workers" ]; do f=picture_$((mine+i))_0000.png; [ -s "$f" ] || { echo "a strip is missing" >&2; exit 1; }; mv "$f" "$part/$i.png"; set -- "$@" -i "$part/$i.png"; how="$how[$i]"; i=$((i+1)); done
if [ "$workers" -gt 1 ]; then how="${how}vstack=inputs=$workers"; else how=null; fi
ffmpeg -loglevel error -y "$@" -filter_complex "$how" -frames:v 1 "$out"
