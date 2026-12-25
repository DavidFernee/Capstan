#!/bin/sh
# Shapes and the ground's pictures for the page, from the twins and this folder. About half a minute.
set -eu
cd "$(dirname "$0")/../../.."; . research/keel-flight/sources.sh; baking; mkdir -p $F/build/page
./build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o $F/build/bake $BAKING $F/programs/bake.cap; chmod +x $F/build/bake; cd $F/build
./bake solid - > solid.txt
{ for k in 0 1 2 3 4 5 6 7 8; do echo far $k; done; for k in 0 1 2 3; do echo field $k; echo runway $k; done; } | xargs -P 4 -L 1 ./bake
python3 ../web/pack.py . page
