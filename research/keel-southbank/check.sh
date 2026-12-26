#!/bin/sh
# Builds Southbank with the native Capstan compiler, checks it, and writes both versions of it down for a page.
#   research/keel-southbank/check.sh         after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."
N=research/keel-southbank
mkdir -p "$N/build"
. "$N/sources.sh"
for p in checks near_down light_down; do
    build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$p" $SOUTHBANK "$N/programs/$p.cap"
    chmod 700 "$N/build/$p"
done
"$N/build/checks"
"$N/build/near_down" > "$N/build/southbank.txt"
"$N/build/light_down" > "$N/build/southbank-light.txt"
wc -l "$N/build/southbank.txt" "$N/build/southbank-light.txt"
