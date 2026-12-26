#!/bin/sh
# Builds Keel tennis with the native Capstan compiler (no C compiler, no other language) and runs its checks.
#   research/keel-athletes/tennis/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../../.."; T=research/keel-athletes/tennis; mkdir -p "$T/build"
. "$T/sources.sh"
make_() { out=$1; shift; rm -f "$T/build/$out"; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$T/build/$out" "$@" && chmod 700 "$T/build/$out"; }
bad=0
for p in ball stroke run able; do make_ "${p}_checks" $MEASURED "$T/programs/${p}_checks.cap"; "$T/build/${p}_checks" || bad=1; done                                     # able: nobody does what a body cannot
make_ drill_checks $TRAINING "$T/programs/drill_checks.cap"; "$T/build/drill_checks" || bad=1                                                    # players at training
make_ drilled $TRAINING "$T/programs/drilled.cap"
make_ agility_checks $AGILITY "$T/programs/agility_checks.cap"; "$T/build/agility_checks" || bad=1
make_ settle $MEASURED "$T/programs/settle.cap"
make_ acting $TRAINING "$T/programs/acting.cap"
make_ photo $(leaving borne $KITTED) lib/shroud/png.cap "$T/programs/photo.cap"
make_ figure $KITTED $FIGURE_ "$T/programs/figure.cap"
make_ crew $CREWED "$T/programs/crew.cap"
make_ crew_checks $CREWED "$T/programs/crew_checks.cap"; "$T/build/crew_checks" || bad=1
make_ arena_checks $ARENA "$T/programs/arena_checks.cap"; "$T/build/arena_checks" || bad=1
make_ arena_photo $ARENA "$T/programs/arena_photo.cap"
make_ arena_film $ARENA "$T/programs/arena_film.cap"
exit $bad
