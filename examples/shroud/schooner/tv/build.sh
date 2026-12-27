#!/bin/sh
# Stills of the television's screens.   build.sh OUT [NAME:KEYS...]     (needs make build/capstanc and Pillow; keys are in main.cap)
set -eu
out=$(mkdir -p "$1" && cd "$1" && pwd); shift
cd "$(dirname "$0")/../../../.."; M=examples/shroud/schooner; S=lib/shroud; mkdir -p build
./bin/capstan build --strict -o build/schooner-tv $S/geom.cap $S/color.cap $S/path.cap $S/raster.cap $S/png.cap $S/ttf.cap $S/text.cap $S/theme.cap $S/view.cap $S/layout.cap $S/paint.cap $S/a11y.cap $S/ui.cap \
  $M/dots.cap $M/kit.cap $M/flags.cap $M/pilot/brush.cap $M/pilot/harbour.cap $M/games/library.cap $M/tv/marks.cap $M/tv/art.cap $M/tv/stock.cap $M/tv/mate.cap $M/tv/tv.cap $M/tv/screens.cap $M/tv/games.cap $M/tv/main.cap
[ $# -gt 0 ] || set -- home: home_shelf:drrr guide:doo play:o quick:om find:drrodro mate:dro mate_hear:Ty mate_funny:droo mate_keep:drododro likes:drododroddro broadcaster:drrrro programs:drrrrrrrrrro settings:drrrrrrrrrrro who:uo aldis:drrrrrrrrrrooo ask:drrrrrrrrrrooos call:drrrrrrrrrrooosro signin:pp reel:drrro plugged:drrrrrrrrrrodrro games:drrrrrrrrro game:drrrrrrrrrorro
for n in "$@"; do
  name=${n%%:*}
  ./bin/capstan-launch build/schooner-tv "$out" $M/fonts "$name" $(echo "${n#*:}" | sed "s/./& /g") && python3 -I $M/tv/join.py "$out" "$name" &
  jobs_="${jobs_:-} $!"
done
for j in $jobs_; do wait "$j"; done
