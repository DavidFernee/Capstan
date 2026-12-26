#!/bin/sh
# People for the platforms, from a tree that has Keel's new people (keel-athletes) and the ships' way of writing them down.   people/passengers.sh TREE OUT_FOLDER
# In TREE, research/keel-k7/tools/crew_down.sh must have made build/people/crew0.csv to crew7.csv (some three minutes).
# When that library moves on, its people come here by running both again: PEOPLE_TREE=/a/checkout/of/the/newest sh research/keel-k7/tools/crew_down.sh in TREE, then this, then web/people.py.
# Last made from claude/project-thread-hm7htf (#1367) at dfd350c99.
set -eu
H=$(cd "$(dirname "$0")" && pwd); T=$(cd "$1" && pwd); mkdir -p "$2"; O=$(cd "$2" && pwd); cd "$T"; K=research/keel-k7; mkdir -p $K/build/rail; cp "$H/passengers.cap" $K/build/rail/
L=$(cd $K && python3 -c 'import sources; print(" ".join("research/keel-k7/" + f for f in sources.PEOPLE + ["lib/people/made_from.cap"]))')
build/capstanc build --strict --release --root . -o $K/build/rail/passengers.c $L $K/build/rail/passengers.cap; cc -O2 -std=gnu11 -w -Iruntime $K/build/rail/passengers.c -o $K/build/rail/passengers -lm
cd $K; for i in 0 1 2 3 4 5 6 7; do echo $i; done | xargs -P4 -I{} sh -c "build/rail/passengers {} > '$O/person{}.txt'"
