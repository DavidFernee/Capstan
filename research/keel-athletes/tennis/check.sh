#!/bin/sh
# Builds Keel tennis with the native Capstan compiler (no C compiler, no other language) and runs its checks.
#   research/keel-athletes/tennis/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../../.."; T=research/keel-athletes/tennis; mkdir -p "$T/build"
. "$T/sources.sh"
make_() { out=$1; shift; rm -f "$T/build/$out"; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$T/build/$out" "$@" && chmod 700 "$T/build/$out"; }
bad=0
make_ ball_checks $PLAYED "$T/programs/ball_checks.cap"; "$T/build/ball_checks" || bad=1
make_ stroke_checks $PLAYED "$T/programs/stroke_checks.cap"; "$T/build/stroke_checks" || bad=1
make_ run_checks $PLAYED "$T/programs/run_checks.cap"; "$T/build/run_checks" || bad=1
make_ run_photo $PICTURED "$T/programs/run_photo.cap"
# keel-cloth writes some conditions that --strict asks brackets round, so this one is built without it.
rm -f "$T/build/kit_photo"; build/capstanc-native native --release --root . --rt lib/native/rt.cap -o "$T/build/kit_photo" $KITTED "$T/programs/kit_photo.cap" && chmod 700 "$T/build/kit_photo"
make_ figure $PLAYED "$T/programs/figure.cap"
make_ crew $PLAYED "$T/programs/crew.cap"
make_ crew_checks $PLAYED "$T/programs/crew_checks.cap"; "$T/build/crew_checks" || bad=1
make_ settle $PLAYED "$T/programs/settle.cap"
make_ player_photo $PICTURED "$T/programs/player_photo.cap"
make_ arena_checks $ARENA "$T/programs/arena_checks.cap"; "$T/build/arena_checks" || bad=1
make_ arena_photo $ARENA "$T/programs/arena_photo.cap"
make_ arena_film $ARENA "$T/programs/arena_film.cap"
exit $bad
