#!/bin/sh
# Stills of the house's screens.   build.sh OUT [NAME:SHAPE:KEYS...]     (needs make build/capstanc and Pillow; keys are in main.cap, with commas between)
set -eu
out=$(mkdir -p "$1" && cd "$1" && pwd); shift
cd "$(dirname "$0")/../../../.."; M=examples/shroud/schooner; S=lib/shroud; mkdir -p build
./bin/capstan build --strict -o build/schooner-home $S/geom.cap $S/color.cap $S/path.cap $S/raster.cap $S/png.cap $S/ttf.cap $S/text.cap $S/theme.cap $S/view.cap $S/layout.cap $S/paint.cap $S/a11y.cap $S/ui.cap \
  $M/dots.cap $M/kit.cap $M/flags.cap $M/pilot/brush.cap $M/pilot/harbour.cap $M/tv/marks.cap lib/home/house.cap $M/home/stock.cap $M/home/home.cap $M/home/house.cap $M/home/screens.cap $M/home/main.cap
[ $# -gt 0 ] || set -- house:wall: kitchen:wall:r1 mate:wall:p2 cosy:wall:s0 note:wall:s3 order:wall:s1,o0 armed:wall:s1,o0,y routine:wall:s4,o0 doors:wall:p3 watch:wall:p3,w0,y,f0 food:wall:p4 people:wall:p5 record:wall:p5,h0,y,f1 \
  owner:wall:l1,y,f0 smoke:wall:e0 night:wall:e2 warm:wall:e4 routines:wall:p6 phone_house:phone: phone_order:phone:s1,o0 phone_food:phone:p4 phone_unlock:phone:u1,y,f2
jobs_=
for n in "$@"; do
  name=${n%%:*}; rest=${n#*:}
  ./bin/capstan-launch build/schooner-home "$out" $M/fonts "$name" "${rest%%:*}" $(echo "${rest#*:}" | tr , ' ') && python3 -I $M/home/join.py "$out" "$name" &
  jobs_="$jobs_ $!"
done
for j in $jobs_; do wait "$j"; done
