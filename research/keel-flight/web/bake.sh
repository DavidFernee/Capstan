#!/bin/sh
# What the page draws. The aircraft and the runway come from the twins and this folder; the country from open data, about 400 MB of it the first
# time, kept in build/land. The first time takes about five minutes, and later ones half a minute.
set -eu
cd "$(dirname "$0")/../../.."; . research/keel-flight/sources.sh; baking; mkdir -p $F/build/page
./build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o $F/build/bake $BAKING $F/programs/bake.cap; chmod +x $F/build/bake
./build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o $F/build/noises $NOISES; chmod +x $F/build/noises; cd $F/build
./noises > noises.txt
./bake solid - > solid.txt
# The two in her, from the shared people: four minutes each, side by side. By way of C, which is several times quicker here.
(cd ../../..; crew_of; ./build/capstanc build -o $F/build/crew.c $CREW; tools/capstan-cc -O2 -w -I runtime -o $F/build/crew $F/build/crew.c -lm)
(./crew 0 ${COARSE:-2200} > crew0.txt) & (./crew 1 ${COARSE:-2200} > crew1.txt) & wait; grep -q pilot_line crew0.txt; grep -q mate_line crew1.txt
for k in 0 1 2 3; do echo runway $k; done | xargs -P 4 -L 1 ./bake
cd ../web/land; if [ ! -f ../../build/page/land.bin ]; then python3 land.py fetch avalon.json ../../build/land; python3 land.py cut avalon.json ../../build/land ../../build/page; fi
cd ../../build; python3 ../web/pack.py . page
