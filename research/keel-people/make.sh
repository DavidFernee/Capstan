#!/bin/sh
# The programs of keel-people, compiled in a tree that has the people's libraries and the clothes' in it.
#   make.sh TREE OUT      gives OUT/whole, OUT/packed and OUT/uniform
set -eu
H=$(cd "$(dirname "$0")" && pwd); R=$(cd "$H/../.." && pwd); T=$(cd "$1" && pwd); mkdir -p "$2"; O=$(cd "$2" && pwd); cd "$T"; mkdir -p build/people
made() { out=$1; shift; "$R/build/capstanc" build --strict --release --root . -o "$O/$out.c" "$@"; cc -O2 -std=gnu11 -w "-I$R/runtime" "$O/$out.c" -o "$O/$out" -lm; }
N=research/keel-athletes; . $N/sources.sh; cp "$H"/programs/*.cap build/people/
sed -E 's/^(int kit_\()/export \1/' $N/lib/viewing.cap | grep '^export int kit_(' > build/people/kits.cap
made whole $(leaving "scenes sports three" $LEAN_) $CROWD build/people/whole.cap
M=research/keel-modern; mkdir -p $M/build; . $M/sources.sh
made packed $(leaving moments $PACKED) $M/programs/packed.cap
made uniform $(leaving moments $PACKED) build/people/uniform.cap
