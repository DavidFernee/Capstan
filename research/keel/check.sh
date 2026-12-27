#!/bin/sh
# Checks Keel's way in: every library that is here can be found and built from its card, each example builds, what a program is told is right, and
# `tidy` changes no word.
#   research/keel/check.sh          after `make native build/capstanfmt`, from anywhere; about a minute
set -eu
cd "$(dirname "$0")/../.."; K=research/keel; mkdir -p build; scratch=$(mktemp -d build/keel.XXXXXX); trap 'rm -rf "$scratch"' EXIT; bad=0
pass() { echo "PASS: $*"; }
fail() { echo "FAIL: $*"; bad=1; }

for card in "$K"/libraries/*; do
    name=$(basename "$card")
    for line in says home list guide branch; do grep -q "^$line: ." "$card" || fail "the card of $name has no '$line'"; done
    "$K/keel" list | grep -q "^  $name " || { echo "      $name is on a branch of its own"; continue; }
    if waits=$(sed -n 's/^waits: *//p' "$card") && [ -n "$waits" ]; then      # known not to build here, and why; to be taken off the day it does
        if files=$("$K/keel" files "$name" 2> /dev/null) && build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$scratch/nothing" $files "$K/examples/nothing.cap" > /dev/null 2>&1
        then fail "$name builds now: take 'waits' off its card"; else echo "WAITS: $name does not build here yet: $waits"; fi
        continue
    fi
    if whole=$(sed -n 's/^inside: *//p' "$card") && [ -n "$whole" ]; then      # only ever part of another, which is built with it further down
        if grep -q "^with:.*\b$name\b" "$K/libraries/$whole"; then pass "$name is part of $whole"; else fail "$name says that it is part of $whole, whose card does not have it"; fi
        continue
    fi
    if grep -q '^by: c$' "$card"; then      # its card says that it is too large for the native compiler: that must be so, and all that is wrong with it
        if files=$("$K/keel" files "$name") && build/capstanc build --strict --release --root . -o "$scratch/nothing.c" $files "$K/examples/nothing.cap" > "$scratch/said" 2>&1
        then pass "$name builds from its card, by way of C"; else fail "$name does not build from its card"; head -5 "$scratch/said"; fi
        if build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$scratch/nothing" $files "$K/examples/nothing.cap" > "$scratch/said" 2>&1; then fail "$name now fits the native compiler: take 'by: c' off its card"
        else grep -q 'exceeds AST-node limit' "$scratch/said" || { fail "$name does not build natively, and not for its size"; head -5 "$scratch/said"; }; fi
        continue
    fi
    if grep -q '^by: need$' "$card"; then     # too large to build whole by either compiler: that must be so; `keel build` leaves out what a program does not need, and its example must build that way
        if files=$("$K/keel" files "$name") && ! build/capstanc build --strict --release --root . -o "$scratch/nothing.c" $files "$K/examples/nothing.cap" > "$scratch/said" 2>&1 && grep -q 'exceeds AST-node limit' "$scratch/said"
        then pass "$name is too large to build whole, and for no other reason"; else fail "$name: 'by: need' on its card is wrong"; head -5 "$scratch/said"; fi
        if "$K/keel" build "$K/examples/$name.cap" "$scratch/$name" > "$scratch/said" 2>&1; then pass "the $name example builds with only what it needs"; else fail "the $name example"; head -5 "$scratch/said"; fi
        continue
    fi
    if files=$("$K/keel" files "$name") && build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$scratch/nothing" $files "$K/examples/nothing.cap" > "$scratch/said" 2>&1
    then pass "$name builds from its card"; else fail "$name does not build from its card"; head -5 "$scratch/said"; fi
done

# The list of published people, held against one that is newer, one that is the same and one that is missing.
mkdir -p "$scratch/store"; { echo "9999 | some day | something new"; cat "$K/published"; } > "$scratch/store/published"; echo 0123456789 > "$scratch/store/published.at"
if KEEL_STORE="$scratch/store" "$K/keel" current > "$scratch/said"; then fail "people who are out of date are taken for the newest"; elif grep -q '^OUT OF DATE.*number 9999' "$scratch/said" && grep -q 'something new' "$scratch/said"; then pass "a copy whose people are out of date says so, and what it has not got"; else fail "keel current: $(cat "$scratch/said")"; fi
cp "$K/published" "$scratch/store/published"
if KEEL_STORE="$scratch/store" "$K/keel" current > "$scratch/said"; then pass "and one whose people are the newest says that"; else fail "keel current: $(cat "$scratch/said")"; fi
if "$K/keel" bodies > "$scratch/said"; then pass "nobody draws skin but the shared people and those on the list"; else fail "somebody draws skin of their own"; cat "$scratch/said"; fi
printf '// uses: people\nint main(){Look l=stock_of(OF_SKIN,300,1,0);return 0;}\n' > "$scratch/own_skin.cap"
if "$K/keel" check "$scratch/own_skin.cap" > "$scratch/said" 2>&1; then fail "a program that draws skin of its own passes"; else grep -q "draws somebody's skin itself" "$scratch/said" && pass "a program that draws skin of its own is refused" || { fail "keel check"; head -3 "$scratch/said"; }; fi

for example in people physics; do
    if "$K/keel" build "$K/examples/$example.cap" "$scratch/$example" > /dev/null; then pass "the $example example builds"; else fail "the $example example"; fi
done
said=$("$scratch/physics" | sed -n 's/^600 ms: ball \([0-9]*\) mm.*/\1/p')
# A thing let go from two metres has fallen 9.80665 x 0.6 x 0.6 / 2 metres after six tenths of a second, which leaves 235 mm.
if [ "$said" = 235 ]; then pass "a ball let go from two metres is 235 mm up after 0.6 s"; else fail "after 0.6 s the ball is at '$said' mm and not 235"; fi

for file in "$K"/examples/*.cap "$K"/doors/*.cap $("$K/keel" files physics people | grep '^research/' | sort -u); do
    cp "$file" "$scratch/once.cap"; "$K/keel" tidy "$scratch/once.cap" > /dev/null || fail "$file cannot be tidied"
    cp "$scratch/once.cap" "$scratch/twice.cap"; "$K/keel" tidy "$scratch/twice.cap" > /dev/null
    cmp -s "$scratch/once.cap" "$scratch/twice.cap" || fail "tidying $file twice is not the same as once"
    # Its letters, however they are spaced: a comment may go above its line, so they are counted and not read in order. tidy.py itself compares the words in order.
    [ "$(tr -d ' \n\t' < "$file" | fold -w1 | sort | uniq -c | cksum)" = "$(tr -d ' \n\t' < "$scratch/once.cap" | fold -w1 | sort | uniq -c | cksum)" ] || fail "tidying $file changes it"
done
[ "$bad" = 1 ] || pass "tidying changes no letter of any file, and tidying again changes nothing"

# A program is made again when something it is made from changes, and only then; and one that fails its check is not marked as built.
mkdir -p "$scratch/programs" "$scratch/own"; echo "one" > "$scratch/own/words"
card() { printf 'says: a test\nuses: loose-garments\nown: %s\nmake: echo made >> %s/made; %s\ncheck: %s\n' "$scratch/own" "$scratch" "$1" "$2" > "$scratch/programs/trial"; }
again() { KEEL_PROGRAMS=$scratch/programs KEEL_STORE=$PWD/$scratch/store "$K/keel" rebuild 2>&1 | head -1 | cut -d' ' -f1; }
card true true; first=$(again); second=$(again); echo "two" > "$scratch/own/words"; third=$(again); card true false; fourth=$(again); fifth=$(again); card false true; sixth=$(again)
if [ "$first $second $third $fourth $fifth $sixth" = "rebuilt up rebuilt FAILED FAILED FAILED" ] && [ "$(wc -l < "$scratch/made")" -eq 5 ]
then pass "a program is made again only when what it is made from has changed, and is not marked as built if its making or its check fails"; else fail "rebuilding: $first $second $third $fourth $fifth $sixth"; fi

# One side tidies a crowded file and changes its first line; the other, still crowded, changes its last. Joined, it has both changes and no conflict.
crowded=$K/../keel-physics/lib/body.cap; { echo "// first"; cat "$crowded"; echo "// last"; } > "$scratch/was.cap"
sed 's|^// first$|// first, changed|' "$scratch/was.cap" > "$scratch/theirs.cap"; "$K/keel" tidy "$scratch/theirs.cap" > /dev/null
sed 's|^// last$|// last, changed|' "$scratch/was.cap" > "$scratch/ours.cap"
if "$K/keel" both "$scratch/was.cap" "$scratch/ours.cap" "$scratch/theirs.cap" 2> /dev/null && grep -q '^// first, changed$' "$scratch/ours.cap" && grep -q '^// last, changed$' "$scratch/ours.cap"
then pass "a tidied file and a crowded one join without conflict"; else fail "a tidied file and a crowded one do not join"; fi
# And where both change the same line, that is said and not hidden.
sed 's|^// last$|// last, otherwise|' "$scratch/was.cap" > "$scratch/theirs.cap"; sed 's|^// last$|// last, changed|' "$scratch/was.cap" > "$scratch/ours.cap"
if "$K/keel" both "$scratch/was.cap" "$scratch/ours.cap" "$scratch/theirs.cap" 2> /dev/null; then fail "two changes to one line were joined in silence"
else pass "two changes to one line are a conflict"; fi

# The athletes' front door, where the athletes' training is: what comes out of it, and that there is no way round it.
if "$K/keel" files athletes > /dev/null 2>&1; then
    if "$K/keel" build "$K/examples/athletes.cap" "$scratch/athletes" > /dev/null && "$scratch/athletes" > "$scratch/said"; then pass "the athletes example builds and runs"
    else fail "the athletes example"; fi
    refused() {      # WHY LINE
        printf '// uses: athletes\nint main() {\n    KeelAthlete a = keel_athlete(1);\n    %s\n    return 0;\n}\n' "$2" > "$scratch/refused.cap"
        if "$K/keel" check "$scratch/refused.cap" > "$scratch/said" 2>&1; then fail "$1 was allowed"
        elif grep -q "$3" "$scratch/said"; then pass "$1 is refused"; else fail "$1 is refused for another reason"; head -3 "$scratch/said"; fi
    }
    refused "reaching past the door for somebody's strength" "a.able.quick = 99;" "private field 'able'"
    refused "making somebody up without training them" "KeelAthlete b = new KeelAthlete{number: 1};" "opaque struct KeelAthlete may"
    refused "making up a movement" "KeelMotion m = new KeelMotion{over: 1};" "opaque struct KeelMotion may"
fi

if "$K/keel" show nobody > /dev/null 2>&1; then fail "a library that does not exist was shown"; else pass "a library that does not exist is refused by name"; fi
if "$K/keel" show ../../README.md > /dev/null 2>&1; then fail "a path was taken for a library's name"; else pass "a path is not taken for a library's name"; fi
exit $bad
