#!/bin/sh
# Works out every shoe sound a game needs and packs them for shoes.js: shoes.mp3, shoes.json, hall.mp3.     make.sh OUT      about twenty minutes on four cores; needs `make`, python3 with numpy, and ffmpeg
set -eu
out=${1:?where to}; cd "$(dirname "$0")/../../.."; N=research/keel-sneakers; . "$N/sources.sh"; work=$out/work; mkdir -p "$work/sounds"
bin/capstan build --release --strict $SQUEAK $COURT "$N/programs/court_sound.cap" -o "$work/court_sound"; bin/capstan build --release --strict $SQUEAK $HALL "$N/programs/hall_answer.cap" -o "$work/hall_answer"
# WHICH KIND SPEED (or ASK) NEWTONS SEED: the five basketball shoes and the netball one (1), by their numbers in treads.cap
for w in 0 1 10 11 12 13; do
    for n in 1100 1400 1700; do for v in 105 115 130 145; do for s in 3 11; do echo $w slide $v $n $s; done; done; done
    for v in 17 26; do for s in 4 9; do echo $w turn $v 1400 $s; done; done
    for a in "8 900" "15 1500" "25 2300"; do for s in 1 2 3; do echo $w step $a $s; done; done
done | xargs -P 4 -L 1 sh -c "\"$work/court_sound\" \$0 \$1 \$2 \$3 \$4 > \"$work/sounds/\$0_\$1_\$2_\$3_\$4.txt\""
"$work/hall_answer" > "$work/sounds/hall.txt"; python3 -I "$N/web/pack.py" "$work/sounds" "$out"
