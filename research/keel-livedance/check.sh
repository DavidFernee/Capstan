#!/bin/sh
# Builds everything, and checks what can be checked without the baked dancer (some 350 MB, not kept here).   research/keel-livedance/check.sh [FOLDER]     after `make native`; FOLDER: a baked dancer with dance.txt and plan-sheet.txt
set -eu
cd "$(dirname "$0")"; for p in plan bake readied rules through; do ./draft.sh "$p"; echo "$p builds"; done; web/build.sh; echo "the page's two programs build"
python3 -I -m py_compile web/pack.py web/kept.py web/check.py web/blades.py; for f in live shaders blades page; do cp "web/$f.js" "build/$f.mjs"; node --check "build/$f.mjs"; done; echo "the page reads"
for p in class_told class_room; do class/draft.sh "$p"; echo "$p builds"; done; python3 -I -m py_compile class/web/*.py; for f in class light page; do cp "class/web/$f.js" "build/class-$f.mjs"; node --check "build/class-$f.mjs"; done; echo "the page of the class reads"
node web/scores.mjs build/page ../keel-stave
if [ $# -gt 0 ]; then here=$PWD; cd "$1"; "$here/build/through" 200 1 179; fi
