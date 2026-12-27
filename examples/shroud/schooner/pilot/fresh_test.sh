#!/bin/sh
# Builds and runs the check that what a display keeps is still right. Needs `make build/capstanc`. From anywhere.
set -e
cd "$(dirname "$0")/../../../.."; S=lib/shroud; M=examples/shroud/schooner; P=$M/pilot; W=lib/mainmast; H=lib/halyard
./bin/capstan build --strict -o build/fresh-test $S/geom.cap $S/color.cap $S/path.cap $S/raster.cap $S/png.cap $S/ttf.cap $S/text.cap $S/theme.cap $S/view.cap $S/layout.cap $S/paint.cap $S/a11y.cap $S/ui.cap lib/std/text.cap \
  $H/picture.cap $H/inflate.cap $H/png_read.cap $H/jpeg_read.cap $H/gif_read.cap $H/still.cap $W/names.cap $W/entities.cap $W/html.cap $W/tree.cap $W/foreign.cap $W/css.cap $W/style.cap $W/values.cap $W/ours.cap $W/flow.cap $W/address.cap $W/pictures.cap $W/trusted.cap $W/page.cap \
  $M/dots.cap $M/quick.cap $M/kit.cap $M/things.cap $M/flags.cap $M/previews.cap $M/icons.cap $M/badges.cap $P/brush.cap $P/harbour.cap $P/living.cap $P/desk.cap $P/papers.cap $P/menu.cap $P/screen.cap $P/home.cap $P/lockers.cap $P/programs.cap $P/talk.cap $P/aldis.cap $P/signals.cap $P/sheets.cap $P/web_rules.cap $P/web.cap $P/site.cap $P/host.cap $P/fresh_test.cap
./bin/capstan-launch build/fresh-test examples/shroud/schooner/fonts "$@"
