#!/bin/sh
# Builds the orchestra's checks with the native Capstan compiler (no C compiler, no other language) and runs them.
#   research/keel-concert/check.sh          after `make native`, from anywhere; about five minutes on four processors
# First eleven pairs of simulated hands play nine seconds; then players of four builds take the instruments up; then the hall's echo is held against the measured one.
set -eu
cd "$(dirname "$0")/../.."; ROOT=$(pwd); N=research/keel-concert; mkdir -p "$N/build/played"; . "$N/sources.sh"
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
bad=0
make_ hands_play $PLAYING "$N/programs/hands_play.cap"
make_ seat_checks $SEATED "$N/programs/seat_checks.cap"
make_ hall_echo $HEARD "$N/sound/hall_echo.cap"
(cd "$N/build/played" && printf '%s\n' 0 1 2 3 4 5 6 7 8 9 10 | xargs -P 4 -I{} "$ROOT/$N/build/hands_play" {} 9000) || bad=1
(cd "$N/build/played" && "$ROOT/$N/build/seat_checks") || bad=1
"$N/build/hall_echo" check 20000 || bad=1
exit $bad
