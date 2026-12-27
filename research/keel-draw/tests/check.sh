#!/bin/sh
# Checks the shared renderer. After `make native`, from anywhere; it needs Playwright with a browser. About two minutes.
#   tests/check.sh [refused spoiled try bakes heaven sea people]      all of them unless told which
# refused: what a program must not be able to say. spoiled: thousands of spoiled lists given to the JavaScript. The rest draw one list by the card and by
# Capstan's exact drawing, and say how far apart they are: a floor and a ball by every kind of order, the grain, the sky, open water, and what people wear.
# MOST: how many dots in a hundred may be more than 16 of 255 apart, 1 unless set.
cd "$(dirname "$0")/../../.."; D=research/keel-draw; . $D/sources.sh; mkdir -p build; work=$(mktemp -d build/draw.XXXXXX); trap 'rm -rf "$work"' EXIT
native() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$out" $DRAWING "$@" && chmod +x "$out"; }
refused() {
    for file in $D/refused/*.cap; do
        want=$(sed -n '1s,^// REFUSED: ,,p' "$file")
        if native "$work/no" "$file" > "$work/why" 2>&1; then echo "FAIL: $file is accepted"; return 1; fi
        grep "$file" "$work/why" | grep -q "error.*$want" || { echo "FAIL: $file is refused for another reason"; cat "$work/why"; return 1; }
    done
    echo "PASS: a program cannot say any of the $(ls $D/refused/*.cap | wc -l) things in refused/"
}
spoiled() { native "$work/plain" $D/programs/try.cap && "$work/plain" list > "$work/plain.list" && node $D/tests/spoiled.mjs "$work/plain.list" 20000; }
drawn() {
    size='480 270'; case $1 in sea|people) size='320 180';; esac
    native "$work/$1" $D/programs/$1.cap && "$work/$1" list > "$work/$1.list" && "$work/$1" > "$work/$1.exact" || return 1
    said=$(node $D/tests/compare.mjs "$work/$1.list" "$work/$1.exact" $size 2>&1) || { echo "FAIL: $said"; return 1; }; echo "PASS: $1: $said"
}
[ $# -gt 0 ] || set -- refused spoiled try bakes heaven sea people
running=; for part in "$@"; do ( case $part in refused|spoiled) $part;; *) drawn "$part";; esac ) > "$work/$part.said" 2>&1 & running="$running $part:$!"; done
bad=0; for one in $running; do wait "${one#*:}" || { bad=1; echo "FAIL: ${one%%:*}"; }; cat "$work/${one%%:*}.said"; done
exit $bad
