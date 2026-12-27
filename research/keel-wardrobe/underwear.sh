#!/bin/bash
# Checks every bra, brief and swimsuit of lib/underwear, each on somebody, and five bras made to a size. Run from anywhere: research/keel-wardrobe/underwear.sh      about six minutes on four cores
cd "$(dirname "$0")/../.."; . research/keel-wardrobe/sources.sh; B=$D/build; rm -f $B/underwear_checks
case " $GARMENTS " in *"/underwear.cap "*) ;; *) GARMENTS="$GARMENTS $D/lib/underwear.cap";; esac
build/capstanc build --release -o $B/underwear_checks.c $GARMENTS $D/programs/underwear_checks.cap > $B/underwear_checks.log 2>&1 || { grep -A3 error $B/underwear_checks.log; exit 1; }
tools/capstan-cc -O3 -std=gnu11 -w -Iruntime $B/underwear_checks.c -o $B/underwear_checks -lm || exit 1
# kind, which, on whom: women 0 to 4 in turn for what women wear, men 5 to 7 for what men do, and 8 to 12 for the sizes
{ for i in $(seq 0 18); do echo "0 $i $((i%5))"; done; for i in 0 1 2 3 4; do echo "1 $i $((4-i))"; done; echo "1 0 7"; echo "1 5 6"; echo "1 6 5"; for i in $(seq 0 16); do echo "2 $i $(((i+2)%5))"; done; echo "2 17 6"; echo "2 18 7"; for i in 8 9 10 11 12; do echo "0 0 $i"; done; } | xargs -P 4 -L 1 $B/underwear_checks | tee $B/underwear_checks.txt
[ $(grep -c '^PASS' $B/underwear_checks.txt) = 51 ]
