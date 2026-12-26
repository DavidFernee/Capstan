#!/bin/sh
# Draws Keel cricket's films, a few frames at a time side by side, and joins them if ffmpeg is there.
#   research/keel-athletes/cricket/film.sh stumps|clean|ground|drive|single OUT          after check.sh, and for `ground`, `drive` and `single`, on the Melbourne Cricket Ground, after research/keel-sport/check.sh. `stumps` takes about half an hour on four cores, the others some hours
set -eu
what=$1; mkdir -p "$2"; out=$(cd "$2" && pwd); cd "$(dirname "$0")"; b=$PWD/build; cd "$out"
number() { od -An -tu"$3" -j"$2" -N"$3" "$1" | tr -d ' '; }                         # a whole number of $3 bytes, the least first, as od reads it on the machines this is for
# One moment after another comes out of on_ground, and each goes into a file of its own: STEM_FRAME.kfg.
posed() { stem=$1; one_of "$2" "$3" "$4" "$5" "$6" "$7" > "$stem.all"; at=0; f=$3
    while [ "$f" -le "$4" ]; do n=$(number "$stem.all" $((at+4)) 4); m=$(number "$stem.all" $((at+8)) 4); size=$((13+n*20+m*9)); size=$((size+$(number "$stem.all" $((at+size-1)) 1)*20))
        tail -c +$((at+1)) "$stem.all" | head -c "$size" > "${stem}_$f.kfg"; at=$((at+size)); f=$((f+1)); done; rm "$stem.all"; }
if [ "$what" = stumps ]; then
    seq 0 5 149 | xargs -P 4 -I{} sh -c "'$b/stumps' 20 {} \$(( {} + 4 )) 2000 16 800"
    ! command -v ffmpeg >/dev/null || ffmpeg -loglevel error -y -framerate 25 -start_number 10000 -i stumps_%d.png -c:v libx264 -crf 17 -pix_fmt yuv420p stumps.mp4
elif [ "$what" = ground ]; then
    one_of() { "$b/on_ground" "$1" "$2" "$3" "$4" "$5" | "$b/dressed" "$6"; }; export moments=$b/../../../keel-sport/build/moments CAPSTAN_MAX_HEAP=6000000000
    cp "$b"/../../../keel-sport/build/figures/crowd_*.kfn .                                     # who is in the stands
    posed A2 2 966 1030 40000 1000 0; posed C2 2 1048 1090 8000 1000 0                        # A: in real time from behind the bowler's arm. C: the wicket, five times slower. Each player needs 5 GB, so two at a time
    posed C0 0 1048 1090 8000 1300 90 & posed A1 1 966 1030 40000 2000 128; wait; posed A0 0 966 1030 40000 2300 128
    # The crowd needs most of 7 GB, and each picture after the first half of one more: so one at a time, and four pictures each.
    export CAPSTAN_MAX_HEAP=9000000000
    { seq 966 4 1030 | sed 's/^/A /'; seq 1048 4 1090 | sed 's/^/C /'; } | xargs -P 1 -L 1 sh -c '
        n=4; if [ $0 = A ]; then view="-36000 2300 1700 4000 1150 0 8200"; who="A0 A2 A1"; [ $1 -lt 1030 ] || n=1; else view="14600 1150 -5600 9500 850 0 4600"; who="C0 C2"; [ $1 -lt 1088 ] || n=3; fi
        "$moments" 200 $view 960 540 24 60 705 10058 0 270 $1 $n -1 $who > $0_$1.raw'
    ! command -v ffmpeg >/dev/null || cat $(ls A_*.raw | sort -t_ -k2 -n) $(ls C_*.raw | sort -t_ -k2 -n) | ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 960x540 -framerate 25 -i - -c:v libx264 -crf 17 -pix_fmt yuv420p ground.mp4
elif [ "$what" = drive ]; then                                 # ball 102 of lib/game's match: driven to cover, in real time from behind square, then the stroke five times slower from the off side
    one_of() { "$b/game_ground" 102 "$1" "$2" "$3" "$4" "$5" | "$b/dressed" "$6"; }; export moments=$b/../../../keel-sport/build/moments CAPSTAN_MAX_HEAP=5000000000
    cp "$b"/../../../keel-sport/build/figures/crowd_*.kfn .
    posed A2 2 980 1052 40000 1000 0; posed C2 2 1048 1100 8000 1000 0
    posed A0 0 980 1052 40000 2300 200 & posed C0 0 1048 1100 8000 1500 100 & posed A4 14 980 1052 40000 3500 400 & wait
    posed A1 1 980 1052 40000 3000 350 & posed A3 3 980 980 40000 2300 128 & posed A5 15 980 980 40000 2300 128 & wait
    f=981; while [ "$f" -le 1052 ]; do for s in A3 A5; do cp ${s}_980.kfg ${s}_$f.kfg; done; f=$((f+1)); done            # these two only wait
    export CAPSTAN_MAX_HEAP=7000000000
    printf '%s\n' 'C 1048 27' 'C 1075 26' 'A 980 37' 'A 1017 36' | xargs -P 2 -L 1 sh -c '
        if [ $0 = A ]; then view="19058 2200 6000 2158 900 -4700 18700"; who="A0 A1 A2 A3 A4 A5"; else view="3058 1300 -6000 8858 950 -100 4300"; who="C0 C2"; fi
        "$moments" 200 $view 960 540 18 60 705 10058 0 270 $1 $2 -1 $who > $0_$1.raw'
    ! command -v ffmpeg >/dev/null || cat A_980.raw A_1017.raw C_1048.raw C_1075.raw | ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 960x540 -framerate 25 -i - -c:v libx264 -crf 17 -pix_fmt yuv420p drive.mp4
elif [ "$what" = single ]; then                                # ball 32: dropped at the batter's feet and a run taken, in real time from behind square, then the other batter's bat slid in, four times slower
    one_of() { "$b/game_ground" 32 "$1" "$2" "$3" "$4" "$5" | "$b/dressed" "$6"; }; export moments=$b/../../../keel-sport/build/moments CAPSTAN_MAX_HEAP=5000000000
    cp "$b"/../../../keel-sport/build/figures/crowd_*.kfn .
    posed A2 2 988 1110 40000 1000 0; posed B2 2 1320 1373 10000 1000 0; posed A5 15 988 988 40000 3000 250
    posed A0 0 988 1110 40000 4500 250 & posed A3 3 988 1110 40000 4500 250 & posed A1 1 988 1110 40000 4500 250 & wait
    posed B3 3 1320 1373 10000 2000 120 & posed B1 1 1320 1373 10000 4000 250 & wait
    f=989; while [ "$f" -le 1110 ]; do cp A5_988.kfg A5_$f.kfg; f=$((f+1)); done                # mid-off only waits
    export CAPSTAN_MAX_HEAP=5500000000
    # Each run of `moments` keeps more in memory the longer it goes: so eighteen pictures at a time.
    { seq 988 18 1110 | sed 's/^/A /'; seq 1320 18 1373 | sed 's/^/B /'; } | xargs -P 1 -L 1 sh -c '
        n=18; [ $1 -lt 1096 ] || [ $0 = B ] || n=15; if [ $0 = A ]; then view="19058 2200 6000 5150 490 400 8000"; who="A0 A1 A2 A3 A5"; else view="11500 900 8000 8200 750 2500 5000"; who="B3 B1 B2"; fi
        "$moments" 200 $view 960 540 18 60 705 10058 0 270 $1 $n -1 $who > $0_$1.raw'
    ! command -v ffmpeg >/dev/null || cat $(ls A_*.raw | sort -t_ -k2 -n) $(ls B_*.raw | sort -t_ -k2 -n) | ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 960x540 -framerate 25 -i - -c:v libx264 -crf 17 -pix_fmt yuv420p single.mp4
else                                                           # the bowler from the off side, then the batter and the wicket, at half speed
    { seq 960 4 1007 | sed 's/^/2 /'; seq 1010 4 1041 | sed 's/^/1 /'; } | xargs -P 4 -L 1 sh -c "'$b/clean' \$0 \$1 \$(( \$1 + 3 )) 20000 16 960 1000"
fi
