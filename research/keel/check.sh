#!/bin/sh
# Checks Keel's way in: every library that is here can be found and built from its card, each example builds, what a program is told is right, and
# `tidy` changes no word.
#   research/keel/check.sh          after `make native build/capstanfmt`, from anywhere; about a minute
set -eu
cd "$(dirname "$0")/../.."; K=research/keel; scratch=$(mktemp -d); trap 'rm -rf "$scratch"' EXIT; bad=0
pass() { echo "PASS: $*"; }
fail() { echo "FAIL: $*"; bad=1; }

for card in "$K"/libraries/*; do
    name=$(basename "$card")
    for line in says home list guide branch; do grep -q "^$line: ." "$card" || fail "the card of $name has no '$line'"; done
    "$K/keel" list | grep -q "^  $name " || { echo "      $name is on a branch of its own"; continue; }
    if files=$("$K/keel" files "$name") && build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$scratch/nothing" $files "$K/examples/nothing.cap" > "$scratch/said" 2>&1
    then pass "$name builds from its card"; else fail "$name does not build from its card"; head -5 "$scratch/said"; fi
done

for example in people physics; do
    if "$K/keel" build "$K/examples/$example.cap" "$scratch/$example" > /dev/null; then pass "the $example example builds"; else fail "the $example example"; fi
done
said=$("$scratch/physics" | sed -n 's/^600 ms: ball \([0-9]*\) mm.*/\1/p')
# A thing let go from two metres has fallen 9.80665 x 0.6 x 0.6 / 2 metres after six tenths of a second, which leaves 235 mm.
if [ "$said" = 235 ]; then pass "a ball let go from two metres is 235 mm up after 0.6 s"; else fail "after 0.6 s the ball is at '$said' mm and not 235"; fi

for file in "$K"/examples/*.cap "$K"/doors/*.cap $("$K/keel" files physics people | grep '^research/' | sort -u); do
    "$K/keel" tidy --filter < "$file" > "$scratch/once.cap"; "$K/keel" tidy --filter < "$scratch/once.cap" > "$scratch/twice.cap"
    cmp -s "$scratch/once.cap" "$scratch/twice.cap" || fail "tidying $file twice is not the same as once"
    # Its letters, however they are spaced: a comment may go above its line, so they are counted and not read in order. tidy.py itself compares the words in order.
    [ "$(tr -d ' \n\t' < "$file" | fold -w1 | sort | uniq -c | cksum)" = "$(tr -d ' \n\t' < "$scratch/once.cap" | fold -w1 | sort | uniq -c | cksum)" ] || fail "tidying $file changes it"
done
[ "$bad" = 1 ] || pass "tidying changes no letter of any file, and tidying again changes nothing"

if "$K/keel" show nobody > /dev/null 2>&1; then fail "a library that does not exist was shown"; else pass "a library that does not exist is refused by name"; fi
if "$K/keel" show ../../README.md > /dev/null 2>&1; then fail "a path was taken for a library's name"; else pass "a path is not taken for a library's name"; fi
exit $bad
