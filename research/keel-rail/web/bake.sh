#!/bin/sh
# Makes the page's data: the world, the shapes, the surfaces and the trees.   bake.sh FOLDER_FOR_DOWNLOADS
set -eu
D=$(mkdir -p "$1" && cd "$1" && pwd); cd "$(dirname "$0")/../../.."; . research/keel-rail/sources.sh; baking; P=$PWD/$R/build/page; mkdir -p "$P"
./build/capstanc build -o $R/build/bake.c $BAKING $R/programs/bake.cap; tools/capstan-cc -O2 -std=gnu11 -w -I runtime -o $R/build/bake $R/build/bake.c
$R/build/bake cars > $R/build/cars.txt; $R/build/bake places > $R/build/places.txt
./build/capstanc build -o $R/build/bake_car.c $ROAD $R/programs/bake_car.cap; tools/capstan-cc -O2 -std=gnu11 -w -I runtime -o $R/build/bake_car $R/build/bake_car.c; $R/build/bake_car > $R/build/hatch_raw.txt; python3 -I $R/web/pack_car.py $R/build/hatch_raw.txt $R/build/hatch.txt
python3 $R/web/pack_shapes.py "$P/shapes.bin" $R/build/cars.txt $R/build/places.txt $R/build/hatch.txt
# The bus that replaces the trains, in a file of its own: it is only fetched when there is one to drive.
./build/capstanc build -o $R/build/bake_bus.c $ROAD $R/programs/bake_bus.cap; tools/capstan-cc -O2 -std=gnu11 -w -I runtime -o $R/build/bake_bus $R/build/bake_bus.c; $R/build/bake_bus > $R/build/bus_raw.txt; python3 -I $R/web/pack_car.py $R/build/bus_raw.txt $R/build/bus.txt; python3 $R/web/pack_shapes.py "$P/bus.bin" $R/build/bus.txt
# The people are Keel's shared people: people/passengers.sh makes them. FOLDER/people holds them.
if [ -d "$D/people/ways" ]; then python3 $R/web/people.py "$D/people" "$P"; fi
python3 $R/web/stuffs.py "$D/surfaces" "$P"; python3 $R/web/trees/trees.py "$D/trees" "$P"; (cd $R/web/world && python3 cut.py "$D/maps" "$P")
