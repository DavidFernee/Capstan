#!/bin/sh
# The people of the fairground, all from Keel's shared people, clothes and hair: nobody and nothing of them is made here. When those change, run this again.
#   people/fairgoers.sh TREE BUILT OUT      TREE: a checkout with keel-athletes, its crowd and keel-eating (#1400) in it. BUILT: what research/keel-people/make.sh made. Then web/bake.sh OUT.
# people/fairgoers.txt says who. First how each of them stands, walks, sits, rides and eats, kept to what a body can do; then the people themselves, by keel-people. With WAYS=1, only the first.
set -eu
H=$(cd "$(dirname "$0")" && pwd); R=$(cd "$H/../../.." && pwd); T=$(cd "$1" && pwd); B=$(cd "$2" && pwd); mkdir -p "$3/ways"; O=$(cd "$3" && pwd)
(cd "$T"; N=research/keel-athletes; . $N/sources.sh; mkdir -p build/fair
# Some of what is wanted is private to its file: it is built from a copy in which those few names are public.
sed -E 's/^(struct Bend_|Bend_ bend_to_|P3 mm_at_)/export \1/' $N/crowd/lib/fan.cap > build/fair/fan.cap
E=research/keel-eating/lib; FLOSS="research/keel-hands/lib/pinch.cap research/keel-hands/lib/cupped.cap research/keel-visage/lib/chew.cap $E/clear.cap $E/arms.cap $E/floss.cap $E/reach.cap $E/meal.cap build/fair/tumbler.cap"; cp "$H/fairgoer_ways.cap" build/fair/
# A hand round a cup is keel-eating's; of how somebody drinks from it nothing is wanted.
{ grep '^export const int SLANT=' $E/sip.cap; sed -n '/^export Grasp tumbler_grip/,/^    return new Grasp/p' $E/sip.cap; } > build/fair/tumbler.cap
# This asks for bodies alone, with nothing on them, and the compiler takes a program of a certain size and no more.
{ sed -n '/^int chance_of_/,/^    return b;}/p;/^export struct Bend_/,/return new Bend_/p;/^export P3 mm_at_/p' build/fair/fan.cap; grep -v '^export Athlete' $N/lib/hometown.cap; sed -n '/^export const int BORNE_BONES/,/^\/\/ Which bones a place/p' $N/lib/borne.cap; grep '^export Stance fitting_pose' $N/lib/tailor.cap; grep '^export void send_\(moves\|place\)_' $N/crowd/lib/bundle.cap; } > build/fair/bodies.cap
HAIRS=$(for f in $HAIR; do case "$f" in */fibre.cap) ;; *) basename "$f" .cap;; esac; done)
"$R/build/capstanc" build --strict --release --root . -o "$O/fairgoer_ways.c" $(without "sports tape outline likeness feeling borne scenes anyone viewing girths three touch oval person tailor shod gear swim_cap suit barber tresses tail blade belly relief person_parts felt $(echo $HAIRS)") $N/lib/sender.cap $N/lib/footwork.cap build/fair/bodies.cap $FLOSS build/fair/fairgoer_ways.cap
cc -O2 -std=gnu11 -w "-I$R/runtime" "$O/fairgoer_ways.c" -o "$O/fairgoer_ways" -lm)
grep -E '^[0-9]' "$H/fairgoers.txt" | (cd "$O"; xargs -P"${WORKERS:-2}" -L1 sh -c './fairgoer_ways $1 $2 > ways/$1.kfg' make)
[ -n "${WAYS:-}" ] || WAYS="$O/ways" sh "$R/research/keel-people/people.sh" "$B" "$O" < "$H/fairgoers.txt"
