#!/bin/sh
# A film of several players moving at once on the Melbourne Cricket Ground, from a file in plays/moving, joined by ffmpeg at 25 pictures a second.
#   research/keel-sport/programs/play.sh PLAY OUT.mp4 W H SAMPLES PLATE [WORKERS]          PLAY: ruck, tackle or passage; the rest as programs/film.sh has it
# A play may be several shots, one cut to after another: each begins at its `view`, and has its own `times` and its own players. SHOT draws one of them by itself.
# A shot with a line `match SEED FROM MANY MIDDLE_X MIDDLE_Z` is of a stretch of a whole match, thought out by research/keel-athletes/football/game: its rows are WHO COARSE FEW, WHO as football/game/cast has it and the others as match/figure has them, and `cast SEED FROM MANY 98` says who is where and what MIDDLE is.
# FROM and MANY, and VIEW (X Y Z AX AY AZ ACROSS), may be set. EVERY too: 40 ms from one picture to the next is as it happens, 20 is half speed. MOVER, CAST, PARTED, DRESSED and PLAY_PHOTO name the built programs.
set -eu
[ $# -ge 6 ] || { sed -n 2,6p "$0"; exit 2; }
here=$(cd "$(dirname "$0")/.." && pwd); play=$here/plays/moving/$1.txt out=$2 w=$3 h=$4 samples=$5 plate=$6; [ -s "$play" ] || { echo "no such play: $1" >&2; exit 2; }
case $out in /*) ;; *) out=$PWD/$out;; esac
free=$(awk '/^MemAvailable/{print int($2*85/100)}' /proc/meminfo 2>/dev/null || echo 8000000); room=$((free/6500000)); [ "$room" -ge 1 ] || room=1
cpus=$(getconf _NPROCESSORS_ONLN); [ "$room" -le "$cpus" ] || room=$cpus; workers=${7:-$room}
mover=${MOVER:-$here/build/mover}; cast=${CAST:-$here/build/cast}; parted=${PARTED:-$here/build/parted}; dressed=${DRESSED:-$here/build/dressed}; photo=${PLAY_PHOTO:-$here/build/play_photo}; takes=$here/../keel-athletes/football/takes
shots=$(awk '$1=="view"{n++}END{print n+0}' "$play"); one=${SHOT:-}; [ "$shots" -ge 1 ] || { echo "no view in $play" >&2; exit 2; }; [ "$shots" -eq 1 ] || [ -n "$one" ] || [ -z "${FROM:-}${MANY:-}${VIEW:-}" ] || { echo "FROM, MANY and VIEW are for one shot: say which with SHOT" >&2; exit 2; }
"$here/programs/crowd.sh"; figures=$here/build/figures; cd "$figures"; stamp=$(cksum < "$mover" | cut -d' ' -f1); part=$(mktemp -d); trap 'rm -rf "$part"' EXIT INT TERM; every=40; all=0; k=0; mine=$(($$*100))
shot=1; while [ "$shot" -le "$shots" ]; do if [ -n "$one" ] && [ "$one" -ne "$shot" ]; then shot=$((shot+1)); continue; fi
lines=$(sed 's/#.*//' "$play" | awk -v n="$shot" '$1=="view"{k++}k==n'); rows=$(echo "$lines" | awk 'NF==12'); set -- $(echo "$lines" | awk '$1=="view"{$1="";print}'); minutes=$8; view=${VIEW:-$1 $2 $3 $4 $5 $6 $7}
set -- $(echo "$lines" | awk '$1=="times"{$1="";print}'); from=${FROM:-$1} every=${EVERY:-$2} many=${MANY:-$3}
# Everybody is made once, as many at a time as there are processors; each is kept, by what she does and how finely.
# Two in contact are told of each other, so that neither goes into the other.
echo "$rows" | while read -r side who move coarse few before after rest; do [ -n "$side" ] || continue; f=${stamp}_${side}_${who}_${move}_${every}_${coarse}_${few}_${before}_${after}.kfm; other=
    if [ "$move" -ge 200 ] && [ "$move" -lt 10000 ]; then other=$(echo "$rows" | awk -v m="$move" '$3==m+100||($3==m-100&&m>=300){print $1,$2;exit}'); fi; [ -s "$f" ] || echo "$f $side $who $move $every $coarse $few $before $after${other:+ $other}"; done |
( cd "$takes"; export mover figures; xargs -r -P "$cpus" -L 1 sh -c 'f=$figures/$1; shift; "$mover" "$@" > "$f.part" && mv "$f.part" "$f"' make )
them=$(echo "$rows" | while read -r side who move coarse few before after x z turn met has; do [ -n "$side" ] || continue; echo "${stamp}_${side}_${who}_${move}_${every}_${coarse}_${few}_${before}_${after}.kfm $x $z $turn $met $has"; done)
set -- $(echo "$lines" | awk '$1=="match"{$1="";print}')
if [ $# -ge 5 ]; then stage=$(cat "$cast" "$parted" "$dressed" | cksum | cut -d' ' -f1)_$1_$2_$3; stretch="$1 $2 $3"; place="$4 $5"; cut=$(echo "$lines" | awk '$1!="match"&&NF==3')
    # First what everybody does; then two in contact are kept out of each other, one contest after another; then each is dressed.
    [ -s "${stage}_98.txt" ] || (cd "$takes"; "$cast" $stretch 98) > "${stage}_98.txt"; b=${stage}_99_0_0.kfm; [ -s "$b" ] || { (cd "$takes"; "$cast" $stretch 99) > "$b.part"; mv "$b.part" "$b"; }
    if echo "$cut" | while read -r who coarse few; do [ -s "${stage}_$who.csv" ] || echo missing; done | grep -q missing; then
        echo "$cut" | while read -r who coarse few; do echo "$stage $stretch $who"; done | ( export cast takes figures; xargs -r -P "$cpus" -L 1 sh -c 'cd "$takes"; "$cast" $2 $3 $4 $5 > "$figures/$1_$5.new"' make )
        awk '$1=="contest"' "${stage}_98.txt" | while read -r _ a c from_ long held _; do [ -s "${stage}_$a.new" ] && [ -s "${stage}_$c.new" ] || continue
            "$parted" "${stage}_$a.new" "${stage}_$c.new" "$from_" "$long" "$held" < /dev/null | awk -F, -v a="${stage}_$a.new.part" -v c="${stage}_$c.new.part" 'NF==6{o=a;a=c}{print > o}'; mv "${stage}_$a.new.part" "${stage}_$a.new"; mv "${stage}_$c.new.part" "${stage}_$c.new"; done
        echo "$cut" | while read -r who coarse few; do mv "${stage}_$who.new" "${stage}_$who.csv"; done; fi
    echo "$cut" | while read -r who coarse few; do f=${stage}_${who}_${coarse}_${few}.kfm; [ -s "$f" ] || echo "$f ${stage}_$who.csv $coarse $few"; done |
        ( export dressed; xargs -r -P "$cpus" -L 1 sh -c 'f=$1; shift; "$dressed" "$@" > "$f.part" && mv "$f.part" "$f"' make )
    them=$(echo "$cut" | while read -r who coarse few; do echo "${stage}_${who}_${coarse}_${few}.kfm $place 0 0 99999"; done; echo "${stage}_99_0_0.kfm $place 998 0 0"); fi
pids=; i=0
while [ "$i" -lt "$workers" ]; do a=$((many*i/workers)); b=$((many*(i+1)/workers))
    CAPSTAN_MAX_HEAP=${CAPSTAN_MAX_HEAP:-$((free/workers*1024))} "$photo" $((mine+i)) 0 $view "$w" "$h" "$samples" "$plate" "$minutes" $((from+a*every)) "$every" $((b-a)) $them & pids="$pids $!"; i=$((i+1))
done
for p in $pids; do wait "$p"; done; for f in picture_$$[0-9][0-9]_*.png; do mv "$f" "$part/$(printf %06d "$k").png"; k=$((k+1)); done; all=$((all+many)); shot=$((shot+1))
done
[ "$k" -eq "$all" ] || { echo "some pictures are missing" >&2; exit 1; }
ffmpeg -loglevel error -y -framerate 25 -i "$part/%06d.png" -c:v libx264 -crf 17 -pix_fmt yuv420p -movflags +faststart "$out"
