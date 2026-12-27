#!/bin/sh
# Makes everything the page needs from the shared Keel people and the match, so that whatever is mended in the shared bodies, faces, hair or hands is in the page after one command.
#
#   web/make.sh OUT [people|moves|drills|all]          SEED=13 which match; FROM=0 the first of it, ms; MOMENTS=22500 how much of it, 40 ms each (a quarter)
#
# Then serve this folder's index.html, *.js and OUT together. About a quarter of an hour on four cores, 4 GB. Needs python3 with numpy, scipy and Pillow for pack.py and crowd.py.
set -e
here=$(cd "$(dirname "$0")" && pwd); root=$(cd "$here/../../../.." && pwd); out=${1:?where to}; what=${2:-all}; seed=${SEED:-13}; from=${FROM:-0}; many=${MOMENTS:-22500}; work=$out/work; mkdir -p "$work/skins" "$work/moves"
cd "$root"; N=research/keel-athletes/netball; . $N/sources.sh
. research/keel/making.sh; mkdir -p "$N/build"      # each is built beside check.sh's own, through C, which makes the quicker programs
built() { [ "$work/$1" -nt "$here/../programs/$1.cap" ] && [ -z "$FRESH" ] || { ONLY_C=1 made "$N/build/$1" $2 "$N/programs/$1.cap" && cp "$N/build/$1" "$work/$1"; }; }
# Everybody gives way to everybody, so the fourteen come out of one program together: m0 to m13, each as long as the next.
apart() { split -n 14 -d -a 2 "$1/m0" "$1/of"; for w in 0 1 2 3 4 5 6 7 8 9; do mv "$1/of0$w" "$1/m$w"; done; for w in 10 11 12 13; do mv "$1/of$w" "$1/m$w"; done; }
if [ "$what" = people ] || [ "$what" = all ]; then
    FRESH=1 built skin "$SKINNED"
    # near: COARSE FEW CELL HEAD HAIRS; far: the same for whoever is a long way off
    for q in '0 0' '0 1' '0 2' '0 3' '0 4' '0 5' '0 6' '1 0' '1 1' '1 2' '1 3' '1 4' '1 5' '1 6' '2 0' '2 1'; do echo "$q 1500 20 330 40 100 $seed n"; echo "$q 6000 60 700 110 800 $seed f"; done | xargs -P 3 -L 1 sh -c "\"$work/skin\" \$0 \$1 \$2 \$3 \$4 \$5 \$6 \$7 > \"$work/skins/\$8\$0\$1.kns\""
    python3 -I "$here/pack.py" "$work/skins" - "$out"
fi
if [ "$what" = moves ] || [ "$what" = all ]; then FRESH=1 built moved "$TAPED"; for w in 0 14 15 16 17 18; do echo $w; done | xargs -P 4 -I W sh -c "\"$work/moved\" $seed $from $many W > \"$work/moves/mW\""; apart "$work/moves"
    FRESH=1 built whistle "$WHISTLED"      # the umpires' whistle, nine blows of it; needs ffmpeg
    for k in 0 1 2 3; do echo "begin$k 5000 380 $((k + 1))"; echo "call$k 5600 290 $((k + 11))"; done > "$work/blows"; echo "end0 5400 1500 21" >> "$work/blows"
    while read -r n pa ms s; do "$work/whistle" $pa $ms $s | ffmpeg -v error -y -f s16le -ar 48000 -ac 2 -i - -b:a 96k "$out/$n.mp3"; done < "$work/blows"
    mkdir -p "$out/match"; python3 -I "$here/pack.py" - "$work/moves" "$out/match"; fi
if [ "$what" = drills ] || [ "$what" = all ]; then FRESH=1 built drilled "$DRILLED"; drills="${WHICH:-0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20}"      # lib/drills has them in this order, and so has page.js
    for k in $drills; do mkdir -p "$work/drill$k" "$out/drill$((k + 1))"; for w in 0 14 15 16 17 18; do echo "$k $w"; done; done | xargs -P 4 -L 1 sh -c "\"$work/drilled\" \$0 \$1 > \"$work/drill\$0/m\$1\""
    for k in $drills; do apart "$work/drill$k"; python3 -I "$here/pack.py" - "$work/drill$k" "$out/drill$((k + 1))"; done; fi
