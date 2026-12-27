#!/bin/sh
# Makes the page's shapes, and its people where people/fairgoers.sh has written them down, and its fairy floss from keel-eating's cloud-full.json and cloud-light.json (its programs/cloud.cap).   web/bake.sh [FOLDER_OF_PEOPLE [FOLDER_OF_FLOSS]]
set -eu
D=""; if [ $# -gt 0 ]; then D=$(cd "$1" && pwd); fi; C=""; if [ $# -gt 1 ]; then C=$(cd "$2" && pwd); fi; cd "$(dirname "$0")/../../.."; . research/keel-carnival/sources.sh; B=$R/build; mkdir -p $B/page
./build/capstanc build -o $B/bake.c $SHAPES $R/programs/bake.cap; tools/capstan-cc -O2 -w -I runtime $B/bake.c -o $B/bake
L="front railway0 railway1 railway2 railway3 rides stalls"; for k in $L ghosts; do echo $k; done | xargs -P4 -I{} sh -c "$B/bake {} > $B/shapes_{}.txt"
python3 research/keel-rail/web/pack_shapes.py $B/page/shapes.bin $(for k in $L; do echo $B/shapes_$k.txt; done)
# The ghost train and whoever is in it come after the park has opened, in a file of their own.
./build/capstanc build -o $B/spooks.c $SPOOKS $R/programs/bake_spooks.cap; tools/capstan-cc -O2 -w -I runtime $B/spooks.c -o $B/bake_spooks; K="bones cloaks guard sheets wraith spider front dragon"; for k in $K; do echo $k; done | xargs -P4 -I{} sh -c "$B/bake_spooks {} > $B/shapes_spook_{}.txt"
python3 research/keel-rail/web/pack_shapes.py $B/page/spooks.bin $B/shapes_ghosts.txt $(for k in $K; do echo $B/shapes_spook_$k.txt; done); python3 $R/web/art.py $B/page/art.webp
# The cars parked outside, from the twins' road vehicles: a small hatch, a sedan, an SUV and a ute. They come after the park has opened too.
./build/capstanc build -o $B/cars.c $CARS_ $R/programs/bake_cars.cap; tools/capstan-cc -O2 -w -I runtime $B/cars.c -o $B/bake_cars; K="0 1 3 6"; for k in $K; do $B/bake_cars $k > $B/car_$k.txt; done; python3 $R/web/pack_cars.py $B/page/cars.bin $(for k in $K; do echo $B/car_$k.txt; done)
if [ -n "$D" ]; then python3 $R/people/pack_fair.py "$D" "$D/ways" $R/people/fairgoers.txt $B/page; fi
if [ -n "$C" ]; then python3 $R/people/pack_floss.py "$C/cloud-full.json" "$C/cloud-light.json" $B/page; fi
