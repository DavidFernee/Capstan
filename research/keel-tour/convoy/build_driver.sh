#!/bin/bash
# Builds write_driver in a checkout that has research/keel-cycle (claude/project-thread-p77v3y).    build_driver.sh CHECKOUT
# Two of its files are copied with a few of their functions opened to others; the checkout's own files are left as they are.
set -eu
here=$(cd "$(dirname "$0")" && pwd); cd "$1"; N=research/keel-cycle; . $N/sources.sh; picture_sources; mkdir -p build convoy; cp "$here/leathers.cap" "$here/write_driver.cap" convoy/
sed 's/^Carved road_shoe(/export &/' $N/lib/saddled.cap > convoy/saddled.cap; sed -E 's/^(void word_|void mark_|Flock_ no_more_than)\(/export &/' $N/lib/written.cap > convoy/written.cap
# People alone: with furniture and materials it is past the compiler's limit on size.
few=$(N=research/keel-athletes; bare $(leaving "likeness feeling tape outline scenes sports three plays oval" $DRAWN))
grep "^export int kit_(" research/keel-athletes/lib/scenes.cap > convoy/kit.cap; few=$(echo "$few" | sed "s|research/keel-athletes/lib/anyone.cap|convoy/kit.cap &|")
files=$(echo "$few research/keel-athletes/lib/sender.cap $WRITTEN" | sed "s|$N/lib/saddled.cap|convoy/saddled.cap|;s|$N/lib/written.cap|convoy/written.cap|")
build/capstanc-native build --strict --release --root . -o build/write_driver.c $files convoy/leathers.cap convoy/write_driver.cap
clang -O2 -march=native -w -Iruntime -o build/write_driver build/write_driver.c -lm -lpthread
