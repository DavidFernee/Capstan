#!/bin/sh
# The menu picture: needs research/keel-twin and research/keel-tack (stacked on lane/keel/saddle).
set -eu
cd "$(dirname "$0")/../.."
mkdir -p build/campaign; T=research/keel-tack; . $T/sources.sh; M=research/keel-maps
./build/capstanc build -o build/menu.c $TACK $M/relics.cap $M/capitals.cap $M/menu.cap
cc -O2 -std=gnu11 -Iruntime build/menu.c -o build/menu.bin
cd build/campaign; ../menu.bin 1440 655 0 1; ../menu.bin 760 1000 1 1; mv still-wide.png menu-wide.png; mv still-tall.png menu-tall.png
