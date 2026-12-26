#!/bin/sh
# Builds Keel sport with the native Capstan compiler (no C compiler, no other language) and runs its checks.
#   research/keel-sport/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; S=research/keel-sport; N=research/keel-twin; mkdir -p "$S/build"
A=research/keel-athletes; mkdir -p "$S/build/figures"
make_() { out=$1; shift; rm -f "$S/build/$out"; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$S/build/$out" "$@" && chmod 700 "$S/build/$out"; }
# The people come from Keel's athletes, whose files name some things as these do: so those programs are built in a shell of their own, and the two meet in files.
( N=$A; . "$A/sources.sh"; make_ write_fan $(leaving "scenes sports three" $LEAN_) $CROWD "$A/crowd/programs/write.cap"; make_ mover $MOVER_ "$A/football/match/mover.cap"; make_ cast $ACTS_ "$A/football/game/cast.cap"; make_ parted $MOVER_ "$A/football/game/acted.cap" "$A/football/game/parted.cap"; make_ dressed $DRESSED_ "$A/football/game/dressed.cap" )
. "$S/sources.sh"
for p in checks grass_photo stadium_photo venue_photo roll_photo row_photo survey match_photo; do make_ $p $SPORT "$S/programs/$p.cap"; done
make_ track_checks $ATHLETICS "$S/programs/track_checks.cap"; "$S/build/track_checks"; make_ athletics_photo $ATHLETICS "$S/programs/athletics_photo.cap"
for p in film_photo play_photo; do make_ $p $FILMING "$S/programs/$p.cap"; done
WRITE_FAN=$PWD/$S/build/write_fan "$S/programs/crowd.sh" "$S/build/figures"
cd "$S/build/figures"; ../mover 0 5 9 40 2600 12 2400 3000 > kicker.kfm & ../mover 0 13 4 40 2600 12 4000 1600 > marker.kfm; wait $!
../checks
