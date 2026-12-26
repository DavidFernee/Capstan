#!/bin/sh
# Makes the page's data: the world, the shapes, the surfaces and the trees.   bake.sh FOLDER_FOR_DOWNLOADS
set -eu
D=$(mkdir -p "$1" && cd "$1" && pwd); cd "$(dirname "$0")/../../.."; . research/keel-rail/sources.sh; baking; P=$PWD/$R/build/page; mkdir -p "$P"
./build/capstanc build -o $R/build/bake.c $BAKING $R/programs/bake.cap; gcc -O2 -w -I runtime -o $R/build/bake $R/build/bake.c
$R/build/bake cars > $R/build/cars.txt; $R/build/bake places > $R/build/places.txt
./build/capstanc build -o $R/build/bake_car.c $ROAD $R/programs/bake_car.cap; gcc -O2 -w -I runtime -o $R/build/bake_car $R/build/bake_car.c; $R/build/bake_car > $R/build/hatch_raw.txt; python3 -I $R/web/pack_car.py $R/build/hatch_raw.txt $R/build/hatch.txt
python3 $R/web/pack_shapes.py "$P/shapes.bin" $R/build/cars.txt $R/build/places.txt $R/build/hatch.txt
# The people are figures of keel-athletes' library: people/passengers.sh writes them out, from a checkout that has it. FOLDER/people holds them.
if [ -f "$D/people/person0.txt" ]; then python3 $R/web/people.py "$P/people.bin" "$D"/people/person?.txt; fi
python3 $R/web/stuffs.py "$D/surfaces" "$P"; python3 $R/web/trees/trees.py "$D/trees" "$P"; (cd $R/web/world && python3 cut.py "$D/maps" "$P")
