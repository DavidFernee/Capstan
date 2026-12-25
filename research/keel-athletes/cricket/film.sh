#!/bin/sh
# Draws Keel cricket's films, a few frames at a time side by side, and joins them if ffmpeg is there.
#   research/keel-athletes/cricket/film.sh stumps|clean|ground OUT          after check.sh, and for `ground`, the Melbourne Cricket Ground, after research/keel-sport/check.sh. `stumps` takes about half an hour on four cores, the others some hours
set -eu
what=$1; mkdir -p "$2"; out=$(cd "$2" && pwd); cd "$(dirname "$0")"; b=$PWD/build; cd "$out"
if [ "$what" = stumps ]; then
    seq 0 5 149 | xargs -P 4 -I{} sh -c "'$b/stumps' 20 {} \$(( {} + 4 )) 2000 16 800"
    ! command -v ffmpeg >/dev/null || ffmpeg -loglevel error -y -framerate 25 -start_number 10000 -i stumps_%d.png -c:v libx264 -crf 17 -pix_fmt yuv420p stumps.mp4
elif [ "$what" = ground ]; then
    export moments=$b/../../../keel-sport/build/moments CAPSTAN_MAX_HEAP=3500000000
    number() { od -An -tu"$3" -j"$2" -N"$3" "$1" | tr -d ' '; }                         # a whole number of $3 bytes, the least first, as od reads it on the machines this is for
    # One moment after another comes out of on_ground, and each goes into a file of its own: STEM_FRAME.kfg.
    posed() { stem=$1; "$b/on_ground" "$2" "$3" "$4" "$5" "$6" "$7" > "$stem.all"; at=0; f=$3
        while [ "$f" -le "$4" ]; do n=$(number "$stem.all" $((at+4)) 4); m=$(number "$stem.all" $((at+8)) 4); size=$((13+n*20+m*9)); size=$((size+$(number "$stem.all" $((at+size-1)) 1)*20))
            tail -c +$((at+1)) "$stem.all" | head -c "$size" > "${stem}_$f.kfg"; at=$((at+size)); f=$((f+1)); done; rm "$stem.all"; }
    posed A2 2 962 1036 40000 1000 0; posed B2 2 1095 1195 4000 1000 0                        # A: in real time from behind the bowler's arm. B: the wicket, ten times slower. Each player needs 5 GB, so two at a time
    posed B0 0 1095 1195 4000 1000 80 & posed A1 1 962 1036 40000 1300 128; posed A0 0 962 1036 40000 1300 128; wait
    { seq 962 5 1036 | sed 's/^/A /'; seq 1095 5 1195 | sed 's/^/B /'; } | xargs -P 3 -L 1 sh -c '
        n=5; if [ $0 = A ]; then view="-36000 2300 1700 4000 1150 0 8200"; who="A0 A2 A1"; else view="14600 1150 -5600 9500 850 0 4600"; who="B0 B2"; [ $1 -lt 1195 ] || n=1; fi
        "$moments" 200 $view 960 540 24 60 705 10058 0 270 $1 $n -1 $who > $0_$1.raw'
    ! command -v ffmpeg >/dev/null || cat $(ls A_*.raw | sort -t_ -k2 -n) $(ls B_*.raw | sort -t_ -k2 -n) | ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 960x540 -framerate 25 -i - -c:v libx264 -crf 17 -pix_fmt yuv420p ground.mp4
else                                                           # the bowler from the off side, then the batter and the wicket, at half speed
    { seq 960 4 1007 | sed 's/^/2 /'; seq 1010 4 1041 | sed 's/^/1 /'; } | xargs -P 4 -L 1 sh -c "'$b/clean' \$0 \$1 \$(( \$1 + 3 )) 20000 16 960 1000"
fi
