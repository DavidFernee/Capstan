#!/bin/sh
# Makes what the page needs from the shared Keel people and the game, so that whatever is mended in the shared bodies is in the page after one command.
#
#   web/make.sh OUT [people|game|all]          people: the twenty-two as they are now; game: the rules, how everybody moves, and the page itself
#
# Then serve OUT. The people take about ten minutes on four cores, the game one. Needs clang that can write WebAssembly, and python3 with numpy for pack.py. The crowd's two pictures come from crowd.py beside this, if the folder CROWD names holds the twenty-four people keel-athletes/crowd writes.
set -eu
here=$(cd "$(dirname "$0")" && pwd); root=$(cd "$here/../../../.." && pwd); mkdir -p "${1:?where to}"; out=$(cd "$1" && pwd); what=${2:-all}; work=$out.work; mkdir -p "$work/skins"
cd "$root"; N=research/keel-athletes; . $N/soccer/sources.sh; S=$N/soccer
# A program too large for the compiler is built again without what it never uses, as research/keel/making.sh does it.
built() { to=$1; shift; CC=clang bin/capstan build "$@" -o "$work/$to" --release --strict 2> "$work/$to.log" && return 0; grep -q "AST-node limit" "$work/$to.log" || { cat "$work/$to.log" >&2; return 1; }
    slim_=$(python3 -I research/keel-athletes/whittle.py "build/whittled/soccer_$to" "$@"); CC=clang bin/capstan build $slim_ -o "$work/$to" --release; }
if [ "$what" != game ]; then built skin $SOCCER_SKIN_ $S/programs/skin.cap
    # SIDE WHO, and as netball/web/make.sh has them for whoever is a long way off
    for t in 3 4; do for p in 0 1 2 3 4 5 6 7 8 9 10; do echo "$t $p"; done; done | xargs -P 3 -L 1 sh -c "\"$work/skin\" \$0 \$1 3000 25 400 60 160 > \"$work/skins/f\$0\$1.kns\""
    python3 -I "$here/pack.py" "$work/skins" "$out"
fi
if [ "$what" != people ]; then built clips $CLIPS_ $S/programs/clips.cap; "$work/clips" | gzip -9 -n > "$out/clips.bin"
    build/capstanc build --root . -o "$work/live.c" $GAME_ $S/programs/play_page.cap
    clang --target=wasm32 -nostdlib -mbulk-memory -O2 -w -std=gnu11 -I$S/web/bare -Iresearch/keel-live -I"$work" -DGAME='"live.c"' -Wl,--no-entry -Wl,--strip-all -Wl,-z,stack-size=262144 -o "$work/soccer.wasm" $S/web/host.c
    cp "$here/index.html" "$here/page.js" "$here/ground.js" $N/netball/web/figures.js "$work/soccer.wasm" "$out/"
    if [ -n "${CROWD:-}" ]; then python3 -I "$here/crowd.py" "$CROWD" "$out"; fi
fi
