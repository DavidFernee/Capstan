#!/bin/bash
# Makes the page of a man and a woman swimming.      make.sh OUT [WHO ...]      from the top of the repository, with build/capstanc built
set -e; OUT=${1:?where to}; shift; WHO=${@:-22 17}; N=research/keel-athletes; W=$(mktemp -d); . $N/sources.sh; mkdir -p "$OUT"
D="$(without "touch feeling crowd gait outline three sports likeness") $POSSIBLE $N/training/frame.cap $N/training/able.cap $SWIMMING"
build/capstanc build --root . -o $W/clips.c $D $N/lib/sender.cap $N/swimming/programs/page_clips.cap; build/capstanc build --root . -o $W/skin.c $D $N/swimming/lib/dressed.cap $N/lib/sender.cap $N/lib/skins.cap $N/swimming/programs/page_skin.cap
for p in clips skin; do cc -O2 -w -Iruntime -o $W/$p $W/$p.c -lm -lpthread; done
for w in $WHO; do echo "$W/skin $w 3000 480 120 > $W/s$w.kns"; for c in 0 1 2; do echo "$W/clips $w $c > $W/c$w-$c.ksw"; done; done | tr '\n' '\0' | xargs -0 -P4 -n1 sh -c
python3 -I $N/swimming/web/pack.py $W "$OUT" $WHO; cp $N/swimming/web/index.html $N/swimming/web/page.js "$OUT"; rm -r "$W"
