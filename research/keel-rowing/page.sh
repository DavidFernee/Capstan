#!/bin/sh
# Makes the page: research/keel-rowing/page.sh MAPS BRIDGE LANDMARKS OUT      after `make native`; Python with numpy, scipy, shapely, pyarrow, pyproj and meshoptimizer.
# MAPS: a folder of Overture's open maps cut as web/site.py says. BRIDGE: Princes Bridge as keel-twin draws it, a triangle to a line: matter, colour, nine places in millimetres.
# LANDMARKS: a folder with mcg.txt, printed by programs/mcg_down built with keel-sport's $SPORT (#1381); hamer.txt, by programs/hamer_down built with keel-twin's $THEATRES (#1385); and that work's spire-far.csv and spire-building.csv.
# The five people take about ten minutes each and 2 GB of memory; two are made at a time.
set -eu
MAPS=$(cd "$1" && pwd); BRIDGE=$(realpath "$2"); MARKS=$(cd "$3" && pwd); mkdir -p "$4"; OUT=$(cd "$4" && pwd); cd "$(dirname "$0")/../.."; N=research/keel-rowing; B=$PWD/$N/build; mkdir -p "$B"; . "$N/sources.sh"; rowing_sources
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$B/$out" "$@"; chmod 700 "$B/$out"; }
make_ strokes_down $SKILLED $ROWS "$N/programs/strokes_down.cap"; make_ splash_down $SKILLED $WATER $ROWS "$N/programs/splash_down.cap"; make_ houses_down $SKILLED $ROWS "$N/lib/timbers.cap" "$N/lib/boathouses.cap" "$N/programs/houses_down.cap"
make_ boats_down $SKILLED $ROWS "$N/lib/timbers.cap" "$N/lib/boats.cap" "$N/programs/boats_down.cap"; make_ crew_down $CREWS "$N/lib/kit.cap" "$N/programs/crew_down.cap"
"$B/strokes_down" > "$B/strokes.txt"; printf '0\n1\n2\n3\n' | xargs -P4 -I{} sh -c '"$0/splash_down" {} > "$0/splash_{}.txt"' "$B"; cat "$B"/splash_[0-3].txt > "$B/splash.txt"        # five minutes
"$B/houses_down" > "$B/houses.txt"; "$B/boats_down" > "$B/boats.txt"
printf '0\n1\n2\n3\n4\n' | xargs -P2 -I{} sh -c '"$0/crew_down" {} > "$0/crew_{}.txt"' "$B"
W=$N/web; python3 $W/strokes.py "$B/strokes.txt" "$OUT/strokes.json"; python3 $W/splash.py "$B/splash.txt" "$OUT/splash.json"; python3 $W/landmarks.py "$MARKS/mcg.txt" "$MARKS/hamer.txt" "$MARKS" "$B/landmarks.npz"; python3 $W/site.py "$MAPS" "$B/site.json"; python3 $W/pack.py "$B/site.json" "$B/houses.txt" "$B/boats.txt" "$BRIDGE" "$B/landmarks.npz" "$OUT/world.bin"
python3 $W/people.py "$OUT/crews.bin" "$B/crew_0.txt" "$B/crew_1.txt" "$B/crew_2.txt" "$B/crew_3.txt" "$B/crew_4.txt"; cp $W/index.html $W/*.js "$OUT"
