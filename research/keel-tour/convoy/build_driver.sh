#!/bin/bash
# Builds write_driver in a checkout that has research/keel-cycle (claude/project-thread-p77v3y).    build_driver.sh CHECKOUT
# Two of its files are copied with a few of their functions opened to others; the checkout's own files are left as they are.
set -eu
here=$(cd "$(dirname "$0")" && pwd); cd "$1"; N=research/keel-cycle; . $N/sources.sh; picture_sources; writer_sources; mkdir -p build convoy; cp "$here/leathers.cap" "$here/write_driver.cap" convoy/
sed 's/^Carved road_shoe(/export &/' $N/lib/saddled.cap > convoy/saddled.cap; sed -E 's/^(void word_|void mark_|struct Fewer_|Fewer_ no_more_than)\b/export &/' $N/lib/written.cap > convoy/written.cap
files=$(echo "$DRAWN $WRITTEN" | tr ' ' '\n' | awk 'NF&&!seen[$0]++' | sed "s|^$N/lib/saddled.cap|convoy/saddled.cap|;s|^$N/lib/written.cap|convoy/written.cap|")
files=$(python3 -I research/keel-athletes/whittle.py build/whittled $files convoy/leathers.cap convoy/write_driver.cap)                       # what it never uses left out
build/capstanc-native build --strict --release --root . -o build/write_driver.c $files
clang -O2 -march=native -w -Iruntime -o build/write_driver build/write_driver.c -lm -lpthread
