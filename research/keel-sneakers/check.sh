#!/bin/sh
# Builds Keel's sneakers with the native Capstan compiler (no C compiler, no other language) and runs what can be measured; then the page's own script, if node is there.
#   research/keel-sneakers/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-sneakers; mkdir -p "$N/build"
. "$N/sources.sh"
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
bad=0
make_ squeak_checks $SQUEAK "$N/programs/squeak_checks.cap"; make_ shoe_checks $STUDIO "$N/programs/shoe_checks.cap"
make_ squeaks $SQUEAK $HALL "$N/programs/squeaks.cap"; make_ court_sound $SQUEAK $COURT "$N/programs/court_sound.cap"; make_ hall_answer $SQUEAK $HALL "$N/programs/hall_answer.cap"; make_ portrait $STUDIO "$N/programs/portrait.cap"; make_ worn $WORN "$N/programs/worn.cap"        # that they fit in the compiler
all=""; for i in 0 1 2 3; do "$N/build/squeak_checks" $i > "$N/build/squeak_$i.txt" & all="$all $!"; done
"$N/build/shoe_checks" || bad=1
for p in $all; do wait $p || bad=1; done; cat "$N"/build/squeak_?.txt
if command -v node >/dev/null; then node "$N/web/shoes_check.js" || bad=1; else echo "SKIP: web/shoes_check.js needs node"; fi
if [ $bad = 0 ]; then echo "keel-sneakers: every check passed"; else echo "keel-sneakers: some checks FAILED"; exit 1; fi
