#!/bin/sh
# The people of the line, all from Keel's shared people, clothes and hair: nobody and nothing of them is made here. When those change, run this again.
#   people/passengers.sh TREE BUILT OUT      TREE: a checkout of the published shared libraries (research/keel/published says where), its compiler made. BUILT: what its research/keel-people/make.sh made. Then web/people.py OUT PAGE.
# people/passengers.txt says who. First how each of them stands, walks and sits, kept to what a body can do; then the people themselves, by keel-people. With WAYS=1, only the first.
set -eu
H=$(cd "$(dirname "$0")" && pwd); T=$(cd "$1" && pwd); B=$(cd "$2" && pwd); mkdir -p "$3/ways"; O=$(cd "$3" && pwd); cd "$T"; N=research/keel-athletes; . $N/sources.sh; mkdir -p build/rail
# Some of what is wanted is private to its file: it is built from a copy in which those few names are public.
sed -E 's/^(struct Bend_|Bend_ bend_to_|P3 mm_at_)/export \1/' $N/crowd/lib/fan.cap > build/rail/fan.cap; cp "$H/passenger_ways.cap" build/rail/
# This asks for bodies alone, with nothing on them, and the compiler takes a program of a certain size and no more.
{ sed -n '/^int chance_of_/,/^    return b;}/p;/^export struct Bend_/,/return new Bend_/p;/^export P3 mm_at_/p' build/rail/fan.cap; grep -v '^export Athlete' $N/lib/hometown.cap; sed -n '/^export const int BORNE_BONES/,/^\/\/ Which bones a place/p' $N/lib/borne.cap; grep '^export Stance fitting_pose' $N/lib/tailor.cap; grep '^export void send_\(moves\|place\)_' $N/crowd/lib/bundle.cap; } > build/rail/bodies.cap
HAIRS=$(for f in $HAIR; do case "$f" in */fibre.cap) ;; *) basename "$f" .cap;; esac; done)
build/capstanc build --strict --release --root . -o "$O/passenger_ways.c" $(without "sports tape outline likeness feeling borne scenes anyone viewing girths three touch oval person tailor shod gear swim_cap suit barber tresses tail blade belly relief person_parts felt $(echo $HAIRS)") $N/lib/sender.cap $N/lib/footwork.cap build/rail/bodies.cap build/rail/passenger_ways.cap
tools/capstan-cc -O2 -std=gnu11 -w -Iruntime "$O/passenger_ways.c" -o "$O/passenger_ways" -lm
grep -E '^[0-9]' "$H/passengers.txt" | (cd "$O"; xargs -P"${WORKERS:-2}" -L1 sh -c './passenger_ways $1 $2 > ways/$1.kfg' make)
[ -n "${WAYS:-}" ] || WAYS="$O/ways" sh research/keel-people/people.sh "$B" "$O" < "$H/passengers.txt"
