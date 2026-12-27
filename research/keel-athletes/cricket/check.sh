#!/bin/sh
# Builds Keel cricket with the native Capstan compiler (no C compiler, no other language) and runs what can be measured, side by side.
#   research/keel-athletes/cricket/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../../.."; N=research/keel-athletes/cricket; mkdir -p "$N/build"
. "$N/sources.sh"
native_() { "${CAPSTANC:-build/capstanc-native}" native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; }
# A program is built whole; only one past the compiler's limit on size is built again without what it never uses.
make_() {
    out=$1; shift; rm -f "$N/build/$out"
    if ! said=$(native_ "$@" 2>&1); then
        case "$said" in *"AST-node limit"*) native_ $(python3 -I research/keel-athletes/whittle.py "$N/build/whittled/$out" "$@") ;; *) echo "$out: $said"; return 1;; esac
    fi
    chmod 700 "$N/build/$out"
}
make_ wicket_checks $WICKET "$N/programs/wicket_checks.cap"
make_ laws_checks $LAWS "$N/programs/laws_checks.cap"
make_ air_checks $WICKET "$N/programs/air_checks.cap"
make_ contact_checks $OVER_ "$N/programs/contact_checks.cap"
make_ over_checks $OVER_ "$N/programs/over_checks.cap"
make_ field_checks $FIELD_ "$N/programs/field_checks.cap"
make_ game_checks $FIELD_ "$N/programs/game_checks.cap"
make_ plan_checks $FIELD_ "$N/programs/plan_checks.cap"
make_ keep_checks $RUNS_ "$N/programs/keep_checks.cap"
make_ catch_checks $RUNS_ research/keel-athletes/programs/watching.cap "$N/programs/catch_checks.cap"
make_ throw_checks $RUNS_ "$N/programs/throw_checks.cap"
make_ able_checks $RUNS_ "$N/programs/able_checks.cap"
make_ run_checks $RUNS_ "$N/programs/run_checks.cap"
make_ training_checks $RUNS_ "$N/programs/training_checks.cap"
make_ clear_checks $CLEAR_ "$N/programs/clear_checks.cap"
make_ people_checks $OVER_ "$N/programs/people_checks.cap"
make_ bowl $WICKET "$N/programs/bowl.cap"
make_ stumps $SEEN_ "$N/programs/stumps.cap"
make_ on_ground $OVER_ "$N/lib/told.cap" "$N/programs/on_ground.cap"
make_ game_ground $TOLD_ "$N/programs/game_ground.cap"
make_ dressed $DRESSED_ "$N/programs/dressed.cap"
run_() { if "$N/build/$1" "$2" >"$N/build/$2.txt" 2>&1; then echo 0; else echo 1; fi >"$N/build/$2.ended"; }
for p in still blow bowled; do run_ wicket_checks $p & done; for p in bat bowl; do run_ people_checks $p & done; run_ air_checks air & run_ laws_checks laws & run_ run_checks run & run_ keep_checks keep & run_ catch_checks catch & run_ throw_checks throws & run_ plan_checks plan & run_ contact_checks contact & for p in good raw; do run_ over_checks $p & done; wait
for p in shadow nets bowling keeping catching fielding running; do run_ training_checks $p & done; wait
run_ able_checks able & run_ clear_checks clear & run_ field_checks field & for p in 1 2 3; do { if "$N/build/game_checks" 120 $p >"$N/build/game$p.txt" 2>&1; then echo 0; else echo 1; fi >"$N/build/game$p.ended"; } & done; wait
bad=0
for p in still blow bowled bat bowl air laws contact good raw run keep throws plan able shadow nets bowling keeping catching fielding running field game1 game2 game3; do cat "$N/build/$p.txt"; [ "$(cat "$N/build/$p.ended")" = 0 ] || bad=1; done
# Some innings go by without anybody getting hold of one, but not three.
hard=$(cat "$N"/build/game?.txt | sed -n 's/^.*the hardest hit leaves at.*: \([0-9]*\); wanted.*/\1/p' | sort -n | tail -1); if [ "${hard:-0}" -ge 28000 ]; then echo "PASS: the hardest hit of the three innings, mm/s: $hard; wanted 28000 or more"; else echo "FAIL: the hardest hit of the three innings, mm/s: ${hard:-0}; wanted 28000 or more"; bad=1; fi
exit $bad
