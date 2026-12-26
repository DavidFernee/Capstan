#!/bin/sh
# Builds Keel soccer's players with the native Capstan compiler (no C compiler, no other language) and runs what can be measured. Under a minute.
#   research/keel-athletes/soccer/check.sh          after `make native`, from anywhere: the players and their moves
#   research/keel-athletes/soccer/check.sh game     the game: its ball, nets, matches, and how everybody moves in them. A few minutes
set -eu
cd "$(dirname "$0")/../../.."; N=research/keel-athletes; mkdir -p "$N/build"; . "$N/soccer/sources.sh"
make_() { out=$1; shift; rm -f "$N/build/soccer_$out"; "${CAPSTANC:-build/capstanc-native}" native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/soccer_$out" "$@" && chmod 700 "$N/build/soccer_$out"; }
if [ "${1:-moves}" = game ]; then MINE_="$RULES_"; ACTED_="$CLIPS_ $GAME_"; HERE_=$N; S=research/keel-sport; N=research/keel-twin; . $S/sources.sh; N=$HERE_
    make_ game $SPORT $MINE_ "$N/soccer/programs/game_checks.cap"; make_ acted $ACTED_ "$N/soccer/programs/acted_checks.cap"
    "$N/build/soccer_game" & one=$!; "$N/build/soccer_acted" & two=$!; bad=0; wait $one || bad=1; wait $two || bad=1; exit $bad; fi
make_ checks $BONES_ "$N/soccer/programs/checks.cap"
make_ strip $BONES_ "$N/soccer/programs/strip.cap"
make_ photo $SOCCER_PHOTO_ "$N/soccer/programs/photo.cap"
make_ figure $SOCCER_FIGURE_ "$N/soccer/programs/figure.cap"
"$N/build/soccer_checks"
