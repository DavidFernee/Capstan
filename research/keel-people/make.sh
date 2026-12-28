#!/bin/sh
# The programs of keel-people, compiled in a tree that has the people's libraries and the clothes' in it.
#   make.sh TREE OUT      gives OUT/whole, OUT/packed, OUT/uniform and OUT/alive
set -eu
H=$(cd "$(dirname "$0")" && pwd); R=$(cd "$H/../.." && pwd); T=$(cd "$1" && pwd); mkdir -p "$2"; O=$(cd "$2" && pwd); cd "$T"; mkdir -p build/people
. research/keel/making.sh; ONLY_C=1; make_() { out=$1; shift; made "$O/$out" "$@"; }
N=research/keel-athletes; . $N/sources.sh; cp "$H"/programs/*.cap build/people/
sed -E 's/^(int kit_\()/export \1/' $N/lib/viewing.cap | grep '^export int kit_(' > build/people/kits.cap
make_ whole $(leaving "scenes sports three" $LEAN_) $CROWD build/people/whole.cap
M=research/keel-modern; mkdir -p $M/build; . $M/sources.sh
make_ packed $(leaving moments $PACKED) $M/programs/packed.cap
make_ uniform $(leaving moments $PACKED) build/people/uniform.cap
make_ alive $(leaving "scenes sports three" $LEAN_) $CROWD $FOOTWORK $BRAWN $WALKED $AFOOT $GESTURES build/people/living.cap build/people/alive.cap
