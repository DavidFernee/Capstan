#!/bin/sh
# Builds Keel's modern clothes with the Capstan compiler, hangs a shirt on a man and a woman in several ways of buttoning it, wet and dry, and a jacket,
# requires each to behave as cloth does, and requires the compiler to refuse each program in refused/ for the reason on its first line.
#   research/keel-modern/check.sh          after `make`, from anywhere
# Through C, since the compiler's own machine code is several times slower at this.
set -eu
cd "$(dirname "$0")/../.."; M=research/keel-modern; mkdir -p "$M/build"
. "$M/sources.sh"
make_() { out=$1; shift; build/capstanc build --release -o "$M/build/$out.c" "$@"; cc -O3 -std=gnu11 -w -Iruntime "$M/build/$out.c" -o "$M/build/$out" -lm; }
for p in checks photo hang handed; do make_ $p $MODERN "$M/programs/$p.cap" & done; wait
bad=0; T=$(mktemp -d)
# WHO MASK RAIN: two at a time, half a minute each
set -- "4 127 0" "4 126 0" "4 124 0" "4 120 0" "4 112 0" "4 0 0" "4 8 0" "4 42 0" "1 127 0" "1 112 0" "1 0 0" "4 120 60" "1 120 60" "4 260 0" "1 260 0"
while [ $# -gt 0 ]; do
    a=$1; shift; b=${1-}; [ $# -eq 0 ] || shift
    "$M/build/checks" $a > "$T/a" 2>&1 & A=$!; B=; if [ -n "$b" ]; then "$M/build/checks" $b > "$T/b" 2>&1 & B=$!; fi
    wait $A || bad=1; cat "$T/a"; if [ -n "$B" ]; then wait $B || bad=1; cat "$T/b"; fi
done
rm -rf "$T"
for f in "$M"/refused/*.cap; do
    want=$(sed -n '1s|^// REFUSED: ||p' "$f")
    if said=$(build/capstanc build --release -o "$M/build/refused.c" $MODERN "$f" 2>&1); then echo "FAIL: accepted: $f"; bad=1
    elif printf '%s' "$said" | grep -Eq "$want"; then echo "PASS: the compiler refuses to $(basename "$f" .cap | tr _ ' ')"
    else echo "FAIL: refused for another reason: $f"; printf '%s\n' "$said" | head -3; bad=1; fi
done
exit $bad
