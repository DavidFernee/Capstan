#!/bin/sh
# The page that sails the tall ships live, into build/web: open build/web/tall-ships.html from any web server.
# Her crew are made by Keel's shared classes of people: run keel-k7/tools/crew_down.sh first, which writes them to keel-k7/build/people. When those classes
# get better, run it again and then this, and the crew on the pages get better too. Without its tables they are drawn K7's older way.
# Needs `make native`, Emscripten (tested with 3.1.6), a C compiler, node and python3 with numpy. A few minutes.
#   research/keel-twin/tallships/build_web.sh          from anywhere
set -eu
cd "$(dirname "$0")/../../.."; N=research/keel-twin; . "$N/sources.sh"; . "$N/tallships/sources.sh"; B=$N/build; W=$B/web; P=$B/packs; mkdir -p "$W" "$P"; H=research/keel-k7
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$B/$out" "$@"; chmod 700 "$B/$out"; }
make_ tallship_pack $PACKING "$N/programs/tallship_pack.cap"; make_ tallship_sail $SAILING "$N/programs/tallship_sail.cap"; make_ k7-pack $(python3 $H/sources.py pack)
build/capstanc build --strict --release --root . -o "$B/tallship_crew.c" $CREWING "$N/programs/tallship_crew.cap"; cc -O2 -std=gnu11 -w -Iruntime -DCAP_ARENA=0 "$B/tallship_crew.c" -o "$B/tallship_crew"
# One voyage, three builds, the same numbers.
build/capstanc build --strict --release --root . -o "$B/tallship_sail.c" $SAILING "$N/programs/tallship_sail.cap"
cc -O2 -std=gnu11 -w -Iruntime "$B/tallship_sail.c" -o "$B/tallship_sail-c"
emcc -O2 -w -DTALLSHIP_TRACE -DK7_ARENA=100663296 -I$H/web/shim -I"$B" -o "$B/tallship_trace.js" "$N/tallships/web/tallship_web.c" -s INITIAL_MEMORY=134217728 -s SINGLE_FILE=1 -s ENVIRONMENT=node 2>/dev/null
"$B/tallship_sail" > "$B/sail-native.txt"; "$B/tallship_sail-c" > "$B/sail-c.txt"; node --no-experimental-fetch "$B/tallship_trace.js" > "$B/sail-wasm.txt"
cmp "$B/sail-native.txt" "$B/sail-c.txt"; cmp "$B/sail-native.txt" "$B/sail-wasm.txt"; echo "PASS: a tall ship's voyage, $(wc -l < "$B/sail-native.txt") checkpoints identical in the native, C and WebAssembly builds"
python3 $H/tools/embed.py
emcc -O3 -w -I$H/web/shim -I"$B" -o "$W/k7web.js" $H/web/k7_web.c "$N/tallships/web/tallship_web.c" $H/host/k7_core.c $H/host/k7_admit.c -s MIN_WEBGL_VERSION=2 -s MAX_WEBGL_VERSION=2 -s SINGLE_FILE=1 -s MODULARIZE=1 -s EXPORT_NAME=K7 -s INITIAL_MEMORY=67108864 -s ALLOW_MEMORY_GROWTH=1 -s ENVIRONMENT=web -s EXPORTED_FUNCTIONS=_malloc,_free,_main -s EXPORTED_RUNTIME_METHODS=GL,UTF8ToString 2>/dev/null
{ for n in bay westgate gem; do echo "$n k7-pack $n light"; done; for n in strand dolphin albatross; do echo "$n k7-pack $n"; done; for i in 0 1 2 3 4 5 6 7; do echo "crew$i tallship_crew $i"; done
  for i in 0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33; do for p in hull port0 port1 port2 star0 star1 star2; do echo "f$i-$p tallship_pack $i $p"; echo "s$i-$p tallship_pack $i $p light"; done; done; } |
  B="$PWD/$B" H="$PWD/$H" xargs -P4 -L1 sh -c 'o=$0; p=$1; shift; (cd "$H"; "$B/$p" "$@") > "$B/packs/$o.k7" || { echo "$o was not packed" >&2; exit 255; }; python3 "$H"/tools/shrink.py "$B/packs/$o.k7" | gzip -9n | base64 -w 120 > "$B/web/$o.k7.txt"'
for i in 0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33; do "$B/tallship_pack" $i figures; done > "$B/figures.txt"
# Three pages, since a page with all of them is over 256 MB: AUSTRALIA, HISTORIC and BRITAIN may hold the address of each, for links from the others.
page_() { python3 "$N/tallships/web/fill.py" "$N/tallships/web/tall-ships.html" "$@" < "$B/figures.txt"; }
page_ 0 19 "Tall Ships" ${HISTORIC:+"$HISTORIC" "Historic tall ships"} ${BRITAIN:+"$BRITAIN" "Britain's tall ships"} > "$W/tall-ships.html"
page_ 19 24 "Historic Tall Ships" ${AUSTRALIA:+"$AUSTRALIA" "More tall ships"} ${BRITAIN:+"$BRITAIN" "Britain's tall ships"} > "$W/historic-ships.html"
page_ 24 34 "Britain's Tall Ships" ${AUSTRALIA:+"$AUSTRALIA" "Australia's tall ships"} ${HISTORIC:+"$HISTORIC" "Historic tall ships"} > "$W/britain-ships.html"
cp $H/web/coast.json "$W/"; ls "$W" | wc -l
