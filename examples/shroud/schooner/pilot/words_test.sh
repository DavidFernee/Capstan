#!/bin/sh
# Builds and runs the checks of language packs, and looks for sentences no pack has. Needs Python and `make build/capstanc`. From anywhere.
set -e
cd "$(dirname "$0")/../../../.."; S=lib/shroud; M=examples/shroud/schooner; P=$M/pilot
./bin/capstan build --strict -o build/words-test $S/geom.cap $S/color.cap $S/path.cap $S/raster.cap $S/png.cap $S/ttf.cap $S/text.cap $S/theme.cap $S/view.cap $S/layout.cap $S/paint.cap $S/a11y.cap $S/ui.cap lib/std/text.cap lib/mate/helpers.cap lib/anchor/document.cap lib/anchor/insight.cap lib/anchor/known.cap lib/anchor/library.cap lib/anchor/complete.cap lib/anchor/design.cap lib/anchor/shown.cap \
  $M/dots.cap $M/quick.cap $M/words.cap $M/kit.cap $M/things.cap $M/flags.cap $M/previews.cap $M/icons.cap $M/badges.cap $P/brush.cap $P/harbour.cap $P/living.cap $P/facts.cap $P/desk.cap $P/papers.cap $P/menu.cap $P/screen.cap $P/home.cap $P/lockers.cap $P/programs.cap $P/talk.cap $P/aldis.cap $P/anchor_sample.cap $P/studio.cap $P/anchor_rules.cap $P/anchor.cap $P/signals.cap $P/sheets.cap $P/host.cap $P/words_test.cap
./bin/capstan-launch build/words-test $M/fonts $P/packs
python3 -I $P/packs/check.py
