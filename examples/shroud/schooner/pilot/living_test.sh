#!/bin/sh
# Builds and runs the checks of living.cap. Needs `make build/capstanc`. From anywhere.
set -e
cd "$(dirname "$0")/../../../.."; S=lib/shroud; P=examples/shroud/schooner/pilot
./bin/capstan build --strict -o build/living-test $S/geom.cap $S/color.cap $S/path.cap $S/raster.cap $S/png.cap $S/ttf.cap $S/text.cap \
  $S/theme.cap $S/view.cap $S/layout.cap $S/paint.cap $S/a11y.cap $S/ui.cap lib/std/text.cap $P/brush.cap $P/harbour.cap $P/living.cap $P/living_test.cap
./bin/capstan-launch build/living-test
