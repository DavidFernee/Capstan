#!/bin/bash
# Builds write_vehicle in a checkout that has keel-twin's road vehicles (claude/project-thread-ev0g0b).    build_vehicle.sh CHECKOUT
set -eu
here=$(cd "$(dirname "$0")" && pwd); cd "$1"; N=research/keel-twin; . $N/sources.sh; mkdir -p build convoy; cp "$here/write_vehicle.cap" convoy/
build/capstanc-native build --strict --release --root . -o build/write_vehicle.c $ROAD convoy/write_vehicle.cap
clang -O2 -march=native -w -Iruntime -o build/write_vehicle build/write_vehicle.c -lm -lpthread
