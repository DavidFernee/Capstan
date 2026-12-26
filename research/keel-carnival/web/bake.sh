#!/bin/sh
# Makes the page's shapes, and its people where people/visitors.sh has written them down.   web/bake.sh [FOLDER_OF_PEOPLE]
set -eu
D=""; if [ $# -gt 0 ]; then D=$(cd "$1" && pwd); fi; cd "$(dirname "$0")/../../.."; . research/keel-carnival/sources.sh; B=$R/build; mkdir -p $B/page
./build/capstanc build -o $B/bake.c $SHAPES $R/programs/bake.cap; gcc -O2 -w -I runtime -o $B/bake $B/bake.c -lm
L="front ghosts railway0 railway1 railway2 railway3 rides stalls"; for k in $L; do echo $k; done | xargs -P4 -I{} sh -c "$B/bake {} > $B/shapes_{}.txt"
python3 research/keel-rail/web/pack_shapes.py $B/page/shapes.bin $(for k in $L; do echo $B/shapes_$k.txt; done)
if [ -n "$D" ]; then python3 $R/people/pack.py page "$D" $B/page; fi
