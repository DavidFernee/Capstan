#!/bin/sh
# Tries the train's rules, and then the page if its data has been baked.
#   research/keel-rail/check.sh        after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; . research/keel-rail/sources.sh; mkdir -p $R/build
for c in checks bus_checks; do build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o $R/build/$c $DRIVING $R/programs/$c.cap; chmod 700 $R/build/$c; $R/build/$c; done
if [ -f $R/build/page/world.bin ] && node -e 'require("playwright")' 2>/dev/null; then sh $R/web/build.sh; node $R/web/check.mjs $R/build/page
else echo "LEFT OUT: the page's check, which needs web/bake.sh to have run, and Node with Playwright"; fi
