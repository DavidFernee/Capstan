#!/bin/sh
# Checks the television's rules at random.   check.sh     (needs make build/capstanc)
set -eu
cd "$(dirname "$0")/../../../.."; M=examples/shroud/schooner; S=lib/shroud; mkdir -p build
./bin/capstan build --strict -o build/schooner-tv-check $S/geom.cap $S/color.cap $S/path.cap $S/raster.cap $S/png.cap $S/ttf.cap $S/text.cap $S/theme.cap $S/view.cap $S/layout.cap $S/paint.cap $S/a11y.cap $S/ui.cap \
  $M/dots.cap $M/kit.cap $M/flags.cap $M/pilot/brush.cap $M/pilot/harbour.cap $M/games/library.cap $M/tv/marks.cap $M/tv/art.cap $M/tv/stock.cap $M/tv/mate.cap $M/tv/tv.cap $M/tv/screens.cap $M/tv/games.cap $M/tv/check.cap
./bin/capstan-launch build/schooner-tv-check
