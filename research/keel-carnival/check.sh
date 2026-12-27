#!/bin/sh
# Tries the rides' rules, and then the page if it has been made.     research/keel-carnival/check.sh        after `make native`, from anywhere
set -eu
cd "$(dirname "$0")/../.."; . research/keel-carnival/sources.sh; mkdir -p $R/build
./build/capstanc build -o $R/build/checks.c $RIDES $R/programs/checks.cap; tools/capstan-cc -O2 -w -I runtime $R/build/checks.c -o $R/build/checks; $R/build/checks
if [ -f $R/build/page/people.bin ] && [ -f $R/build/page/ground.webp ] && node -e 'require("playwright")' 2>/dev/null; then sh $R/web/build.sh; node $R/web/check.mjs $R/build/page
else echo "LEFT OUT: the page's check, which needs web/bake.sh and web/ground.py to have run, and Node with Playwright"; fi
