#!/bin/sh
# Writes capstan/hanging.cap: where her boards and fenders come to hang alongside. Run it again when they hang somewhere else; tests/test_mooring.py says if they do.
set -e
cd "$(dirname "$0")/../../.."
K=research/keel-k7
[ -f $K/capstan/hanging.cap ] || echo 'export const List<int> HANGS=whole_numbers("0.");' > $K/capstan/hanging.cap
build/capstanc build --strict --release --root . -o $K/build/hanging.c $(python3 $K/sources.py mooring | tr ' ' '\n' | grep -v capstan/mooring_test.cap) $K/tools/hanging.cap
cc -O2 -std=gnu11 -w -DCAP_ARENA=0 -Iruntime -o $K/build/hanging $K/build/hanging.c
N=$($K/build/hanging)
{
    echo "// Written by tools/hanging.sh, not by hand. Where the boards and the fenders hang alongside: x, y, z and turn of each board, x, y and z of each fender,"
    echo "// and the two ends of each of their ten lanyards."
    echo "export const List<int> HANGS=whole_numbers(\"$N.\");"
} > $K/capstan/hanging.cap
