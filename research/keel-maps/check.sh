#!/bin/sh
# Plays every first-person action through several ways and checks each. Run from anywhere; needs the compiler (make) and a C compiler.
set -eu
cd "$(dirname "$0")/../.."; M=research/keel-maps; mkdir -p build
L=""; for f in ground actions beersheba_ground trooper condition herd camels wazza wazza_checks school_plan evening evening_checks romani romani_checks magdhaba magdhaba_checks rafa rafa_checks gaza gaza_checks second_gaza second_gaza_checks jerusalem jerusalem_checks jericho jericho_checks condition_checks trooper_checks; do L="$L $M/$f.cap"; done
./build/capstanc build -o build/keel-maps-check.c lib/shroud/*.cap lib/keel/coordinates.cap lib/keel/predicates.cap lib/keel/polygon.cap $L
tools/capstan-cc -O2 -w -std=gnu11 -Iruntime build/keel-maps-check.c -o build/keel-maps-check -lm
python3 -I -S bin/capstan-launch build/keel-maps-check
