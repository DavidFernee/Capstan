#!/bin/sh
# The people of the fairground, from Keel's shared libraries: the crowd that comes to a match (keel-athletes crowd), dressed by the modern fashion library (keel-modern).
#   people/fairgoers.sh TREE OUTFITS OUT [NUMBER...]      TREE has keel-athletes with its crowd (#1381) and keel-eating (#1400) in it. OUTFITS: a folder of outfit_900.kwn and so on, cut for the same numbers.
# Without numbers, all sixteen; with WAYS=1, only how they hold themselves, made in a moment. Then web/bake.sh OUT. Nothing of those libraries is copied here: when they change, run this again.
set -eu
H=$(cd "$(dirname "$0")" && pwd); R=$(cd "$H/../../.." && pwd); T=$(cd "$1" && pwd); W=$(cd "$2" && pwd); mkdir -p "$3"; O=$(cd "$3" && pwd); shift 3
(cd "$T"; N=research/keel-athletes; . $N/sources.sh; mkdir -p build/fair; cp "$H/fairgoer.cap" build/fair/
# Some of what is wanted is private to its file: it is built from copies in which those few names are public.
for f in fan flock; do sed -E 's/^(struct Bend_|Bend_ bend_to_|P3 mm_at_|At_ hat_line_|bool covers_head_|bool own_clothes_|bool tops_out_|void under_cloth_|Borne_ under_hat_)/export \1/' $N/crowd/lib/$f.cap > build/fair/$f.cap; done; CROWD=$(for f in $CROWD; do case "$f" in */fan.cap|*/flock.cap) echo "build/fair/$(basename "$f")";; *) echo "$f";; esac; done)
E=research/keel-eating/lib; FLOSS="research/keel-hands/lib/pinch.cap research/keel-visage/lib/chew.cap $E/clear.cap $E/arms.cap $E/floss.cap $E/reach.cap $E/meal.cap"; cp "$H/fairgoer_ways.cap" build/fair/
made() { out=$1; shift; "$R/build/capstanc" build --strict --release --root . -o "$O/$out.c" "$@"; cc -O2 -std=gnu11 -w "-I$R/runtime" "$O/$out.c" -o "$O/$out" -lm; }
[ -n "${WAYS:-}" ] || made fairgoer $(leaving "scenes sports three" $LEAN_) $CROWD build/fair/fairgoer.cap
# How they hold themselves asks for bodies alone, with nothing on them, and the compiler takes a program of a certain size and no more.
{ sed -n '/^int chance_of_/,/^    return b;}/p;/^export struct Bend_/,/return new Bend_/p;/^export P3 mm_at_/p' build/fair/fan.cap; grep -v '^export Athlete' $N/lib/hometown.cap; sed -n '/^export const int BORNE_BONES/,/^\/\/ Which bones a place/p' $N/lib/borne.cap; grep '^export Stance fitting_pose' $N/lib/tailor.cap; grep '^export void send_\(moves\|place\)_' $N/crowd/lib/bundle.cap; } > build/fair/bodies.cap
HAIRS=$(for f in $HAIR; do case "$f" in */fibre.cap) ;; *) basename "$f" .cap;; esac; done)
made fairgoer_ways $(without "sports tape outline likeness feeling borne scenes anyone viewing girths three touch oval person tailor shod gear barber tresses tail belly relief person_parts felt $(echo $HAIRS)") $N/lib/sender.cap $N/lib/footwork.cap build/fair/bodies.cap $FLOSS build/fair/fairgoer_ways.cap)
# By number, and whether a woman: the same as keel-sport's crowd, whose outfits these are.
[ $# -gt 0 ] || set -- 900 950 1000 1050 1100 1150 1200 1250 1300 1350 1400 1450 1500 1550 1600 1650
cd "$O"; export CAPSTAN_MAX_HEAP="${CAPSTAN_MAX_HEAP:-6200000000}"
for n in "$@"; do i=$(((n-900)/50)); w=0; case $((i%12)) in 1|3|6|8|11) w=1;; esac; cp "$W/outfit_$n.kwn" .; echo "$n $w"; done | xargs -P${WORKERS:-2} -L1 sh -c './fairgoer_ways $1 $2 > ways_$1.kfg; [ -n "${WAYS:-}" ] || { ./fairgoer $1 $2 outfit_$1.kwn > person_$1.part && mv person_$1.part person_$1.kfg; }' make
