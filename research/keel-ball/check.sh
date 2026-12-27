#!/bin/sh
# Builds Keel's ball skills with the native Capstan compiler (no C compiler, no other language), runs what can be measured and puts the skills through training, as many at a time as there are cores: about twenty-five minutes on four.
#   research/keel-ball/check.sh          after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-ball; mkdir -p "$N/build"
. "$N/sources.sh"
make_() { out=$1; shift; "${CAPSTANC:-build/capstanc-native}" native --strict --release --root . --rt lib/native/rt.cap -o "$N/build/$out" "$@"; chmod 700 "$N/build/$out"; }
make_ checks $HELD "$N/programs/checks.cap"
make_ skill $HELD "$N/programs/skill.cap"
make_ training $HELD "$N/programs/training.cap"
jobs_() {
    for p in balls basketball person3 person4 robot3 robot4 cricket fistperson fistrobot markperson markrobot kickperson kickrobot; do echo "checks $p"; done
    for who in person robot; do for p in basketball bounce handball mark bowl; do echo "training $p $who 0"; done; echo "training basketball $who 1"; done
}
rm -f "$N"/build/*.ended
jobs_ | xargs -P "$(nproc)" -I{} sh -c 'f="$1/build/$(echo "$2" | tr " " _)"; if "$1"/build/$2 >"$f.txt" 2>&1; then echo 0; else echo 1; fi >"$f.ended"' sh "$N" {}
bad=0
for p in $(jobs_ | tr ' ' _); do cat "$N/build/$p.txt"; [ "$(cat "$N/build/$p.ended")" = 0 ] || { echo "$p did not pass"; bad=1; }; done
exit $bad
