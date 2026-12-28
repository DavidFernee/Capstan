#!/bin/bash
# Cuts a few garments by themselves, reads them back with lib/loose_read, and nothing of the people, and holds them to what such things weigh. Run from anywhere: research/keel-wardrobe/check.sh
cd "$(dirname "$0")/../.."; . research/keel-wardrobe/sources.sh; B=$D/build; bad=0
. research/keel/making.sh   # what is past the compiler's size limit is built without what it never uses
make_() { ( ONLY_C=1; made $B/$1 $2 $D/programs/$1.cap ) > $B/$1.log 2>&1 || { grep -A3 error $B/$1.log; return 1; }; }
rm -f $B/loose $B/hats $B/weighed $B/hat_fits $B/hat_hair; make_ hat_hair "$PICTURED $D/lib/headwear.cap" & make_ hat_fits "$PICTURED $D/lib/headwear.cap" & make_ loose "$GARMENTS $SENT" & make_ hats "$HEADWEAR $SENT" & make_ weighed "$LOOSE" & wait
[ -x $B/loose ] && [ -x $B/hats ] && [ -x $B/weighed ] && [ -x $B/hat_fits ] && [ -x $B/hat_hair ] || { echo "FAIL: not built"; exit 1; }
# Both have to stay small enough for the native compiler too.
for p in loose hats; do S="$GARMENTS $SENT"; [ $p = loose ] || S="$HEADWEAR $SENT"; if build/capstanc native --rt lib/native/rt.cap -o $B/native_$p $S $D/programs/$p.cap > $B/native_$p.log 2>&1; then echo "PASS $p by the native compiler"; else echo "FAIL $p by the native compiler"; bad=1; fi; done
# A team's kit as a list of garments has to fit beside the athletes' library, less its scenes, likenesses, sports gear and hair for the native one, with only the garments' names, and by both compilers, once what the program never uses is left out (making.sh does that for every program too large to build whole). Four kits are put on four people, and a polo must be turned away.
rm -f $B/in_kit; IN_KIT="$NAMED $D/lib/kit.cap $D/programs/in_kit.cap"; SLIM=$(python3 -I research/keel-athletes/whittle.py $B/whittled/native_in_kit $(bald $(unarmed $(leaving "scenes likeness tape girths" $DRESSED))) $IN_KIT); FULL=$(python3 -I research/keel-athletes/whittle.py $B/whittled/in_kit $PHOTO $IN_KIT)
if build/capstanc native --strict --root . --rt lib/native/rt.cap -o $B/native_in_kit $SLIM > $B/in_kit.log 2>&1 && build/capstanc build --release -o $B/in_kit.c $FULL >> $B/in_kit.log 2>&1 && tools/capstan-cc -O3 -std=gnu11 -w -Iruntime $B/in_kit.c -o $B/in_kit -lm && (cd $B && for k in 0 1 2 3; do ./in_kit $((612+k*37)) 0 64 $k || exit 1; done); then echo "PASS a kit is a list of garments"; else echo "FAIL a kit"; grep -m3 error $B/in_kit.log; bad=1; fi
# name, size, woman, undone; mm from corner to corner when light; between how many grams it has to be, our idea of an ordinary one and wide on purpose; and how many openings it has, 0 for one or more (a glove has slits where its fingers were parted, and the brim of a cap runs out to nothing behind)
one() { f=$1_$2_$3; if [ "$2" = head ]; then $B/hats $1 $3 0 > $B/$f.klg && $B/hats $1 $3 $5 > $B/${f}_light.klg; else $B/loose $1 $2 $3 $4 0 > $B/$f.klg && $B/loose $1 $2 $3 $4 $5 > $B/${f}_light.klg; fi || { echo "FAIL $f: not made"; return; }
    a=$(cd $B; ./weighed $f.klg); b=$(cd $B; ./weighed ${f}_light.klg); g=${a%% g,*}; h=${b%% g,*}; n=$(sed 's/.*metre, \([0-9]*\) corners.*/\1/' <<< "$b"); o=$(sed 's/.* ties, \(-*[0-9]*\) openings.*/\1/' <<< "$a"); d=$((g-h)); ok=1
    [ "$g" -ge $6 ] && [ "$g" -le $7 ] && [ ${d#-} -le 1 ] && [ "$n" -gt 300 ] && [ "$n" -lt 4000 ] || ok=0
    if [ $8 = 0 ]; then [ "$o" -ge 1 ] || ok=0; else [ "$o" = $8 ] && [[ "$b" == *" ties, $8 openings"* ]] || ok=0; fi
    if [ $ok = 1 ]; then echo "PASS $f: $a; light: $n corners"; else echo "FAIL $f: $a / $b"; fi; }
export -f one; export B
printf '%s\n' "t_shirt M 0 0 25 120 200 4" "t_shirt M 1 0 25 90 170 4" "singlet S 1 0 25 60 130 4" "jumper M 0 0 25 350 700 4" "shirt M 0 2 25 140 280 3" "short_shirt M 0 2 25 110 240 3" "polo M 1 2 25 140 280 4" \
    "jeans M 0 0 25 450 850 3" "trousers L 0 0 25 300 650 3" "shorts M 0 0 25 150 350 3" "tracksuit XL 0 0 25 300 600 3" "dress M 1 0 25 110 320 4" "skirt M 1 0 25 70 260 2" "long_dress M 1 0 25 160 450 4" \
    "denim_jacket M 0 2 25 500 1100 3" "coat M 1 1 25 700 1800 3" "hooded_top M 0 2 25 350 800 3" "quilted_jacket M 1 1 25 250 800 3" "sailing_jacket M 0 1 25 350 900 3" \
    "crew_sock M 0 0 8 18 50 0" "long_sock M 1 0 8 25 80 0" "knitted_glove M 0 0 5 12 45 0" "leather_glove M 1 0 5 25 80 0" "singlet XL 0 0 25 80 160 4" "sleeveless_dress XXS 1 0 25 90 260 4" "cap head 0 0 8 25 100 0" "flat_cap head 0 0 8 25 100 0" "soft_cap head 1 0 8 25 100 0" "bucket_hat head 0 0 8 40 130 3" "beanie head 1 0 8 20 100 1" "sun_hat head 1 0 8 40 150 3" | xargs -P 4 -I{} bash -c 'one {}' | tee $B/check.log
[ $(grep -c PASS $B/check.log) = 31 ] || bad=1
# Hats are made to the head they go on, and heads differ: none may come through. Different people for every pair of kinds.
fits() { if $B/hat_fits $1 2 $2 $3 > $B/fits_$1.log; then echo "PASS hats $2 to $3 fit people $1 and on: $(head -1 $B/fits_$1.log)"; else echo "FAIL hats $2 to $3 on people $1 and on"; cat $B/fits_$1.log; fi; }
export -f fits; printf '%s\n' "410 2 3" "523 4 5" "637 6 7" "749 8 9" "860 10 10" | xargs -P 4 -I{} bash -c 'fits {}' | tee $B/fits.log; [ $(grep -c PASS $B/fits.log) = 5 ] || bad=1
# Nor may hair. One person with all their hair and one with the light hair of a crowd, in every kind.
under() { if $B/hat_hair $1 $2 > $B/hair_$1.log; then echo "PASS hair of $1 keeps inside every hat"; else echo "FAIL hair of $1 comes through a hat"; cat $B/hair_$1.log; fi; }
export -f under; printf '%s\n' "611 1" "428 2" | xargs -P 2 -I{} bash -c 'under {}' | tee $B/hair.log; [ $(grep -c PASS $B/hair.log) = 2 ] || bad=1
# What a bra's straps and band press, held to what has been measured on women.
if make_ strap_checks "$STRETCH" && $B/strap_checks > $B/strap_checks.log; then cat $B/strap_checks.log; else echo "FAIL strap_checks"; cat $B/strap_checks.log; bad=1; fi
# Tights under a leotard: cut away where it covers them, one line over the knee, and dyed to the skin.
hosed() { if $B/hose_checks $1 > $B/hose_$1.log && [ $(grep -c PASS $B/hose_$1.log) = 4 ]; then sed "s/$/ ($1)/" $B/hose_$1.log; else echo "FAIL hose_checks $1"; cat $B/hose_$1.log; return 1; fi; }
if make_ hose_checks "$DANCED"; then for w in 2996 4097; do hosed $w || bad=1; done; else echo "FAIL hose_checks: not built"; bad=1; fi
# What a light horseman wears doesn't go into him, whatever his build: 12 is short and broad, 77 heavy, 905 as he comes. Two at a time, for each takes 5 GB.
( . research/keel-modern/sources.sh; make_ light_horse_checks "$MODERN $MOUNTED" ) || bad=1
worn() { if $B/light_horse_checks $1 > $B/worn_$1.log; then echo "PASS a light horseman's clothes on $(head -1 $B/worn_$1.log)"; else echo "FAIL a light horseman's clothes on person $1"; cat $B/worn_$1.log; fi; }
export -f worn; printf '%s\n' 12 77 905 | xargs -P 2 -I{} bash -c 'worn {}' | tee $B/worn.log; [ $(grep -c PASS $B/worn.log) = 3 ] || bad=1
# What is not a garment is refused.
cd $B; head -c 5000 t_shirt_M_0.klg > half.klg; head -c 3000 /dev/zero > none.klg; for f in half none; do if [ "$(./weighed $f.klg)" = "not a garment" ]; then echo "PASS $f refused"; else echo "FAIL $f read"; bad=1; fi; done
exit $bad
