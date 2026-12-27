#!/bin/sh
# Draws the phone screens, and all four side by side as phone-calls.png.   build.sh OUT     (needs make build/capstanc and Pillow)
set -eu
out=$(mkdir -p "$1" && cd "$1" && pwd)
cd "$(dirname "$0")/../../../.."; M=examples/shroud/schooner; P=$M/phone; S=lib/shroud; mkdir -p build
./bin/capstan build --strict -o build/schooner-phone $S/geom.cap $S/color.cap $S/path.cap $S/raster.cap $S/png.cap $S/ttf.cap $S/text.cap $S/theme.cap $S/view.cap $S/layout.cap $S/paint.cap $S/a11y.cap $S/ui.cap \
  $M/dots.cap $M/quick.cap $M/kit.cap $M/icons.cap $M/pilot/brush.cap $M/pilot/harbour.cap $P/calls.cap $P/screens.cap $P/main.cap
for n in notice calls who anyone; do ./bin/capstan-launch build/schooner-phone "$out" $M/fonts "$n" & jobs_="${jobs_:-} $!"; done
for j in $jobs_; do wait "$j"; done
python3 -I $P/join.py "$out"
