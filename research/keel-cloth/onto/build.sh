#!/bin/sh
# Builds onto/runners.cap, onto/shown.cap, onto/running_film.cap, onto/sized_up.cap, onto/uniformed.cap and onto/handed_over.cap, which put this folder's garments on the people of research/keel-athletes, with the hands of research/keel-hands and the hair of research/keel-hair.
# None of those is on this branch: run it in a tree that has all four, with the shared people of claude/project-thread-hm7htf at 1af4743b6 or later. It also needs research/keel-cloth/build/pattern_book (see README.md).
#   research/keel-cloth/onto/build.sh
# Then onto/kitted.cap and onto/kit_checks.cap, which put team clothes on them, and need that folder's runs (lib/gait.cap) as well.
# Through the C back end, because the native compiler's code takes several times as long to draw one of these people.
set -eu
cd "$(dirname "$0")/../../.."; O=research/keel-cloth/onto; mkdir -p research/keel-cloth/build
for d in research/keel-athletes research/keel-hands research/keel-hair; do [ -d "$d/lib" ] || { echo "$d is not in this tree"; exit 1; }; done
N=research/keel-athletes; . $N/sources.sh; people=$PHOTO      # the hair is among them, and since 1af4743b6 so is onto/knit.cap
knit=$O/knit.cap; case " $people " in *" $knit "*) knit=;; esac
# Sports and matches that nobody here plays are left out, to stay under the compiler's limit on the size of one program.
unused='athletes/(lib/(matches|sports|outline|easel)\.cap|holding/(three|holding)\.cap)'
[ -z "$knit" ] && unused='athletes/(lib/(matches|sports|outline|easel|likeness|touch|tape|gait|feeling|anyone|crowd)\.cap|holding/(three|holding)\.cap)'      # the newest people have more in them
files=; for f in $people; do printf '%s' "$f" | grep -qE "$unused" || files="$files $f"; done
for p in runners shown running_film sized_up uniformed handed_over gowned; do
    B=research/keel-cloth/build/$p
    build/capstanc build --release -o $B.c $files $knit $O/athlete.cap $O/drawn.cap $O/women.cap $O/swinging.cap $O/people.cap $O/sizing.cap $O/netted.cap $O/worn_by.cap $O/$p.cap
    ${CC:-gcc} -O2 -std=gnu11 -w -Iruntime $B.c -o $B -lm
done
# The kit is a program of its own, because the two together would pass the compiler's limit.
if [ -f "$N/lib/gait.cap" ]; then
    files=; for f in $people; do printf '%s' "$f" | grep -qE 'athletes/(lib/(matches|outline|easel|likeness|touch|tape|sports)\.cap|holding/three\.cap)' || files="$files $f"; done
    for p in kitted kit_checks; do
        B=research/keel-cloth/build/$p
        build/capstanc build --release -o $B.c $files $knit $O/teamwear.cap $O/guernsey.cap $O/teams.cap $O/$p.cap
        ${CC:-gcc} -O2 -std=gnu11 -w -Iruntime $B.c -o $B -lm
    done
fi
