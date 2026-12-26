#!/bin/sh
# Builds the orchestra's checks with the native Capstan compiler (no C compiler, no other language) and runs them.
#   research/keel-concert/check.sh          after `make native`, from anywhere; about five minutes on four processors
#   research/keel-concert/check.sh FOLDER   the same, and then every player made so far in FOLDER (README.md, Running it) is looked over for joints past where they stop, and for arms, legs and instruments inside one another
# First eleven pairs of simulated hands play nine seconds; then players of four builds take the instruments up; then the hall's echo is held against the measured one.
set -eu; MADE=""; if [ $# -gt 0 ]; then MADE=$(cd "$1" && pwd); fi
cd "$(dirname "$0")/../.."; ROOT=$(pwd); N=research/keel-concert; mkdir -p "$N/build/played"; . "$N/sources.sh"
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
bad=0
make_ hands_play $PLAYING "$N/programs/hands_play.cap"
make_ seat_checks $SEATED "$N/programs/seat_checks.cap"
make_ hall_echo $HEARD "$N/sound/hall_echo.cap"
(cd "$N/build/played" && printf '%s\n' 0 1 2 3 4 5 6 7 8 9 10 | xargs -P 4 -I{} "$ROOT/$N/build/hands_play" {} 9000) || bad=1
(cd "$N/build/played" && "$ROOT/$N/build/seat_checks") || bad=1
"$N/build/hall_echo" check 20000 || bad=1
if [ -n "$MADE" ]; then make_ seat_limits $SEATED "$N/programs/seat_limits.cap"
    (cd "$MADE" && ls player-*.txt | sed 's/[^0-9]//g' | sort -n | xargs -P 4 -I{} sh -c '"$0" {} $(({}+1))' "$ROOT/$N/build/seat_limits") || bad=1; fi
exit $bad
