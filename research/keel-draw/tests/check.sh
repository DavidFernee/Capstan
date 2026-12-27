#!/bin/sh
# Draws four lists by the card and by Capstan's exact drawing, and says how far apart they are:  tests/check.sh [try bakes heaven sea]
# try: a floor and a ball that use every kind of order. bakes: the pictures of grain. heaven: the sky. sea: open water, and a boat's worth kept out of it.
# It needs capstanc (make native), a C compiler, and Playwright with a browser. MOST: how many dots in a hundred may be more than 16 of 255 apart, 1 unless set.
here=$(cd "$(dirname "$0")/.." && pwd); root=$here/../..; work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
one() {
    "$root/build/capstanc" build --release -o "$work/$1.c" "$here"/lib/*.cap "$here/programs/$1.cap" && cc -O2 -w -std=gnu11 -I"$root/runtime" "$work/$1.c" -o "$work/$1" -lm || return 1
    run() { python3 -I -S "$root/bin/capstan-launch" "$@"; }
    run "$work/$1" list > "$work/$1.list" && run "$work/$1" > "$work/$1.exact" || return 1
    node "$here/tests/compare.mjs" "$work/$1.list" "$work/$1.exact" "$2" "$3"
}
[ $# -gt 0 ] || set -- try bakes heaven sea
fault=0
for name in "$@"; do
    size='480 270'; [ "$name" = sea ] && size='320 180'
    if said=$(one "$name" $size 2>&1); then echo "$name: $said"; else echo "$name: FAIL $said"; fault=1; fi
done
exit $fault
