#!/bin/sh
# Builds onto/runners.cap and onto/shown.cap, which put this folder's garments on the people of research/keel-athletes with the hair of research/keel-hair.
# Neither is on this branch: run it in a tree that has all three. It also needs research/keel-cloth/build/pattern_book (see README.md).
#   research/keel-cloth/onto/build.sh
# Through the C back end, because the native compiler's code takes several times as long to draw one of these people.
set -eu
cd "$(dirname "$0")/../../.."; O=research/keel-cloth/onto; mkdir -p research/keel-cloth/build
for d in research/keel-athletes research/keel-hair; do [ -f "$d/sources.sh" ] || { echo "$d is not in this tree"; exit 1; }; done
N=research/keel-athletes; . $N/sources.sh; people=$PHOTO; N=research/keel-hair; . $N/sources.sh
# Furniture, buildings and sports that nobody here touches are left out, to stay under the compiler's limit on the size of one program; and borne.cap, a name in which is the hair's too.
unused='lib/(seats|tables|storage|plans|levant|stations|camp|horselines|railway|wells|piano|wanted|suites|settings)\.cap|athletes/lib/(matches|sports|outline|easel|borne)\.cap'
files=; for f in $people $ONTO; do printf '%s' "$f" | grep -qE "$unused" || files="$files $f"; done
for p in runners shown; do
    B=research/keel-cloth/build/$p
    build/capstanc build --release -o $B.c $files $O/knit.cap $O/athlete.cap $O/drawn.cap $O/women.cap $O/$p.cap
    ${CC:-gcc} -O2 -std=gnu11 -w -Iruntime $B.c -o $B -lm
done
