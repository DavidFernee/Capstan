#!/bin/sh
# Build the campaign map and draw it into build/campaign. Run from anywhere.
set -eu
cd "$(dirname "$0")/../.."
mkdir -p build/campaign
S="lib/shroud"; K="lib/keel"; M="research/keel-maps"
./build/capstanc build -o build/campaign.c $S/*.cap $K/coordinates.cap $K/predicates.cap $K/polygon.cap $M/ground.cap $M/forces.cap $M/chart.cap $M/stages.cap $M/page.cap $M/campaign.cap
cc -O2 -std=gnu11 -Iruntime build/campaign.c -o build/campaign.bin
python3 -I -S bin/capstan-launch build/campaign.bin build/campaign
