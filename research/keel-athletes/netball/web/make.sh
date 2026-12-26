#!/bin/sh
# Makes everything the page needs from the shared Keel people and the match, so that whatever is mended in the shared bodies, faces, hair or hands is in the page after one command.
#
#   web/make.sh OUT [people|moves|all]          SEED=13 which match; MOMENTS=22500 how much of it, 40 ms each (a quarter)
#
# Then serve this folder's index.html, *.js and OUT together. About a quarter of an hour on four cores, 4 GB. Needs python3 with numpy, scipy and Pillow for pack.py and crowd.py.
set -e
here=$(cd "$(dirname "$0")" && pwd); root=$(cd "$here/../../../.." && pwd); out=${1:?where to}; what=${2:-all}; seed=${SEED:-13}; many=${MOMENTS:-22500}; work=$out/work; mkdir -p "$work/skins" "$work/moves"
cd "$root"; . research/keel-athletes/netball/sources.sh
made() { [ "$work/$1" -nt "$here/../programs/$1.cap" ] && [ -z "$FRESH" ] || CC=clang bin/capstan build $2 "research/keel-athletes/netball/programs/$1.cap" -o "$work/$1" --release --strict; }
if [ "$what" != moves ]; then
    FRESH=1 made skin "$SKINNED"
    # near: COARSE FEW CELL HEAD HAIRS; far: the same for whoever is a long way off
    for t in 0 1; do for p in 0 1 2 3 4 5 6; do echo "$t $p 3000 60 300 60 170 $seed n"; echo "$t $p 6000 60 700 110 800 $seed f"; done; done | xargs -P 3 -L 1 sh -c "\"$work/skin\" \$0 \$1 \$2 \$3 \$4 \$5 \$6 \$7 > \"$work/skins/\$8\$0\$1.kns\""
fi
if [ "$what" != people ]; then FRESH=1 made moved "$TAPED"; for w in 0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16; do echo $w; done | xargs -P 4 -I W sh -c "\"$work/moved\" $seed 0 $many W > \"$work/moves/mW\""; fi
python3 -I "$here/pack.py" "$work/skins" "$work/moves" "$out"
