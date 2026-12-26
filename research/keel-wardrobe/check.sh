#!/bin/bash
# Cuts a few garments by themselves, reads them back with lib/loose alone, and holds them to what such things weigh. Run from anywhere: research/keel-wardrobe/check.sh
cd "$(dirname "$0")/../.."; . research/keel-wardrobe/sources.sh; B=$D/build; bad=0
build/capstanc build --release -o $B/loose.c $GARMENTS $D/programs/loose.cap > $B/loose.log 2>&1 || { grep -A3 error $B/loose.log; exit 1; }
build/capstanc build --release -o $B/weighed.c $LOOSE $D/programs/weighed.cap > $B/weighed.log 2>&1 || { grep -A3 error $B/weighed.log; exit 1; }
gcc -O3 -std=gnu11 -w -Iruntime $B/loose.c -o $B/loose -lm & gcc -O2 -std=gnu11 -w -Iruntime $B/weighed.c -o $B/weighed -lm & wait
# name size woman undone, and between how many grams it has to be: our idea of an ordinary one, wide on purpose
one() { f=$1_$2_$3; if $B/loose $1 $2 $3 $4 0 > $B/$f.klg && $B/loose $1 $2 $3 $4 25 > $B/${f}_light.klg; then a=$(cd $B; ./weighed $f.klg); b=$(cd $B; ./weighed ${f}_light.klg); else echo "FAIL $f: not made"; return; fi
    g=${a%% g,*}; h=${b%% g,*}; n=$(sed 's/.*metre, \([0-9]*\) corners.*/\1/' <<< "$b"); d=$((g-h)); if [ "$g" -ge $5 ] && [ "$g" -le $6 ] && [ ${d#-} -le 1 ] && [ "$n" -gt 300 ] && [ "$n" -lt 4000 ]; then echo "PASS $f: $a; light: $n corners"; else echo "FAIL $f: $a / $b"; fi; }
export -f one; export B
printf '%s\n' "t_shirt M 0 0 120 200" "t_shirt M 1 0 90 170" "singlet S 1 0 60 130" "jumper M 0 0 350 700" "shirt M 0 2 140 280" "short_shirt M 0 2 110 240" "polo M 1 2 140 280" "jeans M 0 0 450 850" "trousers L 0 0 300 650" "shorts M 0 0 150 350" "tracksuit XL 0 0 300 600" "dress M 1 0 110 320" "skirt M 1 0 70 260" | xargs -P 3 -I{} bash -c 'one {}' | tee $B/check.log
grep -q FAIL $B/check.log && bad=1
# What is not a garment is refused.
cd $B; head -c 5000 t_shirt_M_0.klg > half.klg; head -c 3000 /dev/zero > none.klg; for f in half none; do if [ "$(./weighed $f.klg)" = "not a garment" ]; then echo "PASS $f refused"; else echo "FAIL $f read"; bad=1; fi; done
exit $bad
