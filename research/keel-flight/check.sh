#!/bin/sh
# Builds the game and tries it: the flight model, the whole flight, and the page played with its own keys.
#   research/keel-flight/check.sh        after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; . research/keel-flight/sources.sh; hilly; mkdir -p $F/build
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$F/build/$out" "$@"; chmod 700 "$F/build/$out"; }
make_ flight_checks $FLYING $F/programs/flight_checks.cap; make_ sortie_checks $HILLY $F/programs/sortie_checks.cap; make_ seat_photo $DRAWN $F/programs/seat_photo.cap
make_ crash_checks $CRASH $F/programs/crash_checks.cap; make_ heard_checks $HEARD $F/programs/heard_checks.cap
$F/build/flight_checks; $F/build/sortie_checks; $F/build/heard_checks; for i in 0 1 2 3 4 5 6 7 8 9 10 11 12; do $F/build/crash_checks $i; done
if python3 -c 'import ziglang, numpy, PIL, rasterio, pyproj, pyarrow, shapely, scipy, cv2, mercantile, mgrs' 2>/dev/null && node -e 'require("playwright")' 2>/dev/null; then sh $F/web/bake.sh; sh $F/web/build.sh; node $F/web/check.mjs $F/build/page
else echo "LEFT OUT: the page's check, which needs the Python packages README.md names, and Node with Playwright"; fi
