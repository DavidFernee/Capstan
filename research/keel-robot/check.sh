#!/bin/sh
# Builds Keel's robot hand with the native Capstan compiler (no C compiler, no other language), runs its checks side by side, and requires
# the compiler to refuse each program in refused/ for the reason on its first line.
#   research/keel-robot/check.sh          after `make native`, from anywhere; about two hours on four cores
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-robot; mkdir -p "$N/build"
. "$N/sources.sh"
native() { build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap "$@"; }
native -o "$N/build/checks" $ROBOT "$N/programs/checks.cap"; chmod 700 "$N/build/checks"
native -o "$N/build/arms" $ROBOT "$N/programs/arms.cap"; chmod 700 "$N/build/arms"
native -o "$N/build/minefield" $ROBOT "$N/programs/minefield.cap"; chmod 700 "$N/build/minefield"
native -o "$N/build/whistler" $ROBOT "$N/programs/whistler.cap"; chmod 700 "$N/build/whistler"
native -o "$N/build/hauler" $ROBOT "$N/programs/hauler.cap"; chmod 700 "$N/build/hauler"
native -o "$N/build/slicer" $ROBOT "$N/programs/slicer.cap"; chmod 700 "$N/build/slicer"
native -o "$N/build/squeezer" $ROBOT "$N/programs/squeezer.cap"; chmod 700 "$N/build/squeezer"
# The concertina and the tin whistle: a whole tune each, which take longest and so go first, one that nobody picked, its first bars elsewhere, stopping, and what is refused.
# Hauling on a line: three times and back up, a line and load that nobody picked, elsewhere, stopping, and what is refused.
# Slicing: four slices, a vegetable and cuts that nobody picked, turned and thinner, stopping in the middle of a cut, an arm sent at the blade, and what is refused.
# Mine clearance: a field that nobody picked, nine small ones, and 180 random shapes to be named once they are laid bare.
bad=0; parts="slice-1 slice-102 slice-2 slice-3 slice-4 slice-0 haul-1 haul-103 haul-2 haul-3 haul-0 squeeze-1 whistle-1 mines-1006 whistle-103 whistle-2 whistle-3 whistle-0 squeeze-103 squeeze-2 squeeze-3 squeeze-0 mines-5 mines-6 mines-7 mines-8 mines-1 mines-3 mines-2 mines-0 mines-4 mines-100 mines-101 mines-102 0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29"
# Hands on arms: six parts, wild orders from three starts, and errands that nobody picked from two. Four of the five once found a fault.
arms="0 1 2 3 4 5 402 404 409 1003 1005"; for i in $arms; do parts="$parts arms-$i"; done
# As many at once as there are processors.
export N; printf '%s\n' $parts | xargs -P "$(nproc)" -I{} sh -c 'case {} in arms-*) p=arms;; mines-*) p=minefield;; whistle-*) p=whistler;; squeeze-*) p=squeezer;; haul-*) p=hauler;; slice-*) p=slicer;; *) p=checks;; esac; i={}; i=${i#mines-}; i=${i#whistle-}; i=${i#squeeze-}; i=${i#haul-}; i=${i#slice-}; if "$N/build/$p" "${i#arms-}" > "$N/build/part{}" 2>&1; then echo 0; else echo 1; fi > "$N/build/end{}"'
for i in $parts; do cat "$N/build/part$i"; [ "$(cat "$N/build/end$i")" = 0 ] || { echo "FAIL: part $i"; bad=1; }; done
for f in "$N"/refused/*.cap; do
    want=$(sed -n '1s|^// REFUSED: ||p' "$f"); what=$(basename "$f" .cap | tr _ ' ')
    if said=$(native -o "$N/build/refused" $ROBOT "$f" 2>&1); then echo "FAIL: accepted: $f"; bad=1
    elif printf '%s' "$said" | grep -Eq "$want"; then echo "PASS: the compiler refuses to $what"
    else echo "FAIL: refused for another reason: $f"; printf '%s\n' "$said" | head -3; bad=1; fi
done
exit $bad
