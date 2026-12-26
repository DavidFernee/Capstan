#!/bin/sh
# Makes the page's data: the world, the shapes, the surfaces and the trees.   bake.sh FOLDER_FOR_DOWNLOADS
set -eu
D=$(mkdir -p "$1" && cd "$1" && pwd); cd "$(dirname "$0")/../../.."; . research/keel-rail/sources.sh; baking; P=$PWD/$R/build/page; mkdir -p "$P"
./build/capstanc build -o $R/build/bake.c $BAKING $R/programs/bake.cap; gcc -O2 -w -I runtime -o $R/build/bake $R/build/bake.c
$R/build/bake cars > $R/build/cars.txt; $R/build/bake places > $R/build/places.txt; python3 $R/web/pack_shapes.py "$P/shapes.bin" $R/build/cars.txt $R/build/places.txt
python3 $R/web/stuffs.py "$D/surfaces" "$P"; python3 $R/web/trees/trees.py "$D/trees" "$P"; (cd $R/web/world && python3 cut.py "$D/maps" "$P")
