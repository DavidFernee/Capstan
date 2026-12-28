#!/bin/sh
# Makes what the page needs from the shared Keel people and the game, so that whatever is mended in the shared bodies is in the page after one command.
#
#   web/make.sh OUT [people|game|all]          people: the twenty-two and the referee as they are now; game: the rules, how everybody moves, and the page itself
#
# Then serve OUT. The people take about ten minutes on four cores, the game one. Needs clang that can write WebAssembly, and python3 with numpy for pack.py. The crowd's two pictures, crowd.webp and slopes.webp, come from crowd.py beside this, if the folder CROWD names holds the twenty-four people keel-athletes/crowd writes.
set -eu
here=$(cd "$(dirname "$0")" && pwd); root=$(cd "$here/../../../.." && pwd); mkdir -p "${1:?where to}"; out=$(cd "$1" && pwd); what=${2:-all}; work=$out.work; mkdir -p "$work/skins"
stand=${CROWD:-}; cd "$root"; N=research/keel-athletes; . $N/soccer/sources.sh; S=$N/soccer
# A program too large for the compiler is built again without what it never uses, as research/keel/making.sh does it.
built() { to=$1; shift; CC=clang bin/capstan build "$@" -o "$work/$to" --release --strict > "$work/$to.log" 2>&1 && return 0; grep -q "AST-node limit" "$work/$to.log" || { cat "$work/$to.log" >&2; return 1; }
    slim_=$(python3 -I research/keel-athletes/whittle.py "build/whittled/soccer_$to" "$@"); CC=clang bin/capstan build $slim_ -o "$work/$to" --release; }
if [ "$what" != game ]; then built skin $SOCCER_SKIN_ $S/programs/skin.cap
    # SIDE WHO, and as netball/web/make.sh has them for whoever is a long way off
    for t in 3 4; do for p in 0 1 2 3 4 5 6 7 8 9 10; do echo "$t $p"; done; done | (cat; echo '5 6') | xargs -P 3 -L 1 sh -c "\"$work/skin\" \$0 \$1 3000 25 400 60 160 | python3 -I research/keel-athletes/bytes_of.py skin > \"$work/skins/f\$0\$1.kns\""
    python3 -I "$here/pack.py" "$work/skins" "$out"
fi
if [ "$what" != people ]; then built clips $CLIPS_ $S/programs/clips.cap; "$work/clips" | python3 -I research/keel-athletes/bytes_of.py 4 2:2160 | gzip -9 -n > "$out/clips.bin"
    build/capstanc build --root . -o "$work/live.c" $GAME_ $S/programs/play_page.cap
    cols=$(sed -n 's/.*const int COLS_=\([0-9]*\);.*/\1/p' $S/game/acting.cap); grep -q "COLS = $cols," $N/netball/web/figures.js || { echo "acting.cap has $cols numbers a player and figures.js another count" >&2; exit 1; }
    clang -DCOLS=$cols --target=wasm32 -nostdlib -mbulk-memory -O2 -w -std=gnu11 -I$S/web/bare -Iresearch/keel-live -I"$work" -DGAME='"live.c"' -Wl,--no-entry -Wl,--strip-all -Wl,-z,stack-size=262144 -o "$work/soccer.wasm" $S/web/host.c
    # The whistle: when it goes, which kind (football's numbers for how long and how hard), and where; heard 55 m off. Needs ffmpeg.
    built whistles $BLOWN_
    while read -r n long blows; do "$work/whistles" 0 $long 0 55000 $blows | python3 -I research/keel-athletes/bytes_of.py 2 | ffmpeg -v error -y -f s16le -ar 48000 -ac 1 -i - -b:a 80k "$out/$n.mp3"; done <<'BLOWS'
kick 1700 0 11 0 0
side 1200 0 2 0 0 200 2 0 0
foul 1600 0 12 0 0
half 2400 0 10 0 0 700 13 0 0
full 3000 0 2 0 0 360 2 0 0 720 13 0 0
BLOWS
    cp "$here/index.html" "$here/page.js" "$here/ground.js" $N/netball/web/figures.js "$work/soccer.wasm" "$out/"
    if [ -n "$stand" ]; then python3 -I "$here/crowd.py" "$stand" "$out"; fi
fi
