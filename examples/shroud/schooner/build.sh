#!/bin/sh
# Draws the Schooner mockups.   build.sh OUT [NAME...]     (needs make build/capstanc and Pillow)
set -eu
out=$(mkdir -p "$1" && cd "$1" && pwd); shift
cd "$(dirname "$0")/../../.."; M=examples/shroud/schooner; S=lib/shroud; mkdir -p build
./bin/capstan build --strict -o build/schooner-mockups $S/geom.cap $S/color.cap $S/path.cap $S/raster.cap $S/png.cap $S/ttf.cap $S/text.cap $S/theme.cap $S/view.cap $S/layout.cap $S/paint.cap $S/a11y.cap $S/ui.cap \
  lib/std/text.cap $M/dots.cap $M/quick.cap $M/words.cap $M/kit.cap $M/things.cap $M/flags.cap $M/previews.cap $M/horizon.cap $M/chart.cap $M/log.cap $M/main.cap
[ $# -gt 0 ] || set -- horizon-home horizon-files horizon-give chart-home chart-files log-home log-files
for n in "$@"; do
  ./bin/capstan-launch build/schooner-mockups "$out" $M/fonts "$n" && python3 -I $M/join.py "$out" "$n" &
  jobs_="${jobs_:-} $!"
done
for j in $jobs_; do wait "$j"; done
