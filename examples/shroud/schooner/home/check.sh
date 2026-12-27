#!/bin/sh
# Checks the house's screens at random, and that a stranger's note can't be a request.   check.sh     (needs make build/capstanc)
set -eu
cd "$(dirname "$0")/../../../.."; M=examples/shroud/schooner; S=lib/shroud; mkdir -p build
if out=$(./bin/capstan check lib/home/house.cap $M/home/stock.cap $M/home/home.cap $M/home/refused_note.cap 2>&1); then echo "refused_note.cap compiled"; exit 1; fi
case $out in *CWE-20*) echo "ok: a note can't be passed to Mate as a request (CWE-20)";; *) echo "$out"; exit 1;; esac
./bin/capstan build --strict -o build/schooner-home-check $S/geom.cap $S/color.cap $S/path.cap $S/raster.cap $S/png.cap $S/ttf.cap $S/text.cap $S/theme.cap $S/view.cap $S/layout.cap $S/paint.cap $S/a11y.cap $S/ui.cap \
  $M/dots.cap $M/kit.cap lib/home/house.cap $M/home/stock.cap $M/home/home.cap $M/home/check.cap
./bin/capstan-launch build/schooner-home-check
