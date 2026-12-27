#!/bin/sh
# Makes the page: research/keel-rowing/page.sh MAPS BRIDGE LANDMARKS OUT      after `make native`; Python with numpy, scipy, shapely, pyarrow, pyproj and meshoptimizer.
# MAPS: a folder of Overture's open maps cut as web/site.py says. BRIDGE: Princes Bridge as keel-twin draws it, a triangle to a line: matter, colour, nine places in millimetres.
# LANDMARKS: a folder with mcg.txt, printed by programs/mcg_down built with keel-sport's $SPORT (#1381); hamer.txt, by programs/hamer_down built with keel-twin's $THEATRES (#1385); and that work's spire-far.csv and spire-building.csv.
# The sixteen people take some minutes each and 2 to 4 GB of memory; three are made at a time.
set -eu
MAPS=$(cd "$1" && pwd); BRIDGE=$(realpath "$2"); MARKS=$(cd "$3" && pwd); mkdir -p "$4"; OUT=$(cd "$4" && pwd); cd "$(dirname "$0")/../.."; N=research/keel-rowing; B=$PWD/$N/build; mkdir -p "$B/whittled"; . "$N/sources.sh"; rowing_sources
. research/keel/making.sh; make_() { out=$1; shift; made "$N/build/$out" "$@"; }      # one past the compiler's limit on size is built without what it never uses
make_ strokes_down $SKILLED $ROWS "$N/programs/strokes_down.cap"; make_ splash_down $SKILLED $WATER $ROWS "$N/programs/splash_down.cap"; make_ houses_down $SKILLED $ROWS "$N/lib/timbers.cap" "$N/lib/university.cap" "$N/lib/yarra.cap" "$N/lib/banks.cap" "$N/lib/grammar.cap" "$N/lib/mercantile.cap" "$N/lib/melbourne.cap" "$N/lib/richmond.cap" "$N/lib/boathouses.cap" "$N/programs/houses_down.cap"
make_ boats_down $SKILLED $ROWS "$N/lib/timbers.cap" "$N/lib/boats.cap" "$N/programs/boats_down.cap"; make_ crew_down $CREWS "$N/lib/kit.cap" "$N/programs/crew_down.cap"
"$B/strokes_down" > "$B/strokes.txt"; printf '0\n1\n2\n3\n' | xargs -P4 -I{} sh -c '"$0/splash_down" {} > "$0/splash_{}.txt"' "$B"; cat "$B"/splash_[0-3].txt > "$B/splash.txt"        # five minutes
"$B/houses_down" > "$B/houses.txt"; "$B/boats_down" > "$B/boats.txt"
seq 0 15 | xargs -P3 -I{} sh -c '"$0/crew_down" {} > "$0/crew_{}.txt"' "$B"
W=$N/web; python3 $W/strokes.py "$B/strokes.txt" "$OUT/strokes.json"; python3 $W/splash.py "$B/splash.txt" "$OUT/splash.json"; python3 $W/landmarks.py "$MARKS/mcg.txt" "$MARKS/hamer.txt" "$MARKS" "$B/landmarks.npz"; python3 $W/site.py "$MAPS" "$B/site.json"; python3 $W/pack.py "$B/site.json" "$B/houses.txt" "$B/boats.txt" "$BRIDGE" "$B/landmarks.npz" "$B/world.bin"
sh research/keel-southbank/check.sh; S=research/keel-southbank; python3 $S/web/into_page.py $S/build/southbank.txt $S/build/southbank-light.txt $S/lib/survey.cap "$B/world.bin" "$B/world_all.bin"        # the riverside buildings, and the plain blocks they replace taken out
python3 $W/people.py "$B/crews.bin" $(seq -f "$B/crew_%g.txt" 0 15); python3 $W/squeeze.py "$B/world_all.bin" "$OUT/world.bin"; python3 $W/squeeze.py "$B/crews.bin" "$OUT/crews.bin"; cp $W/index.html $W/*.js $S/web/fronts.js "$OUT"
