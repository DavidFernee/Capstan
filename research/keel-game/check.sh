#!/bin/sh
# Checks the shared game frame: its own checks, what a game must not be able to do, Windward on it against Windward as it was, a small new game, and that what is
# played natively is the same in WebAssembly. After `make native` and `pip install ziglang`, from anywhere; about half a minute.
set -eu
cd "$(dirname "$0")/../.."; G=research/keel-game; . $G/sources.sh; mkdir -p build; scratch=$(mktemp -d build/game.XXXXXX); trap 'rm -rf "$scratch"' EXIT
native() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$out" $GAME_FRAME "$@" && chmod +x "$out"; }
SEA="$(cd research/keel-k7 && python3 sources.py game | tr ' ' '\n' | grep -v '/trace\.cap$')"

frame() { native "$scratch/checks" $G/programs/checks.cap; "$scratch/checks"; }
refused() {
    for file in "$G"/refused/*.cap; do
        want=$(sed -n '1s,^// REFUSED: ,,p' "$file")
        if native "$scratch/no" "$file" > "$scratch/why" 2>&1; then echo "FAIL: $file is accepted"; return 1; fi
        grep "$file" "$scratch/why" | grep -q "error.*$want" || { echo "FAIL: $file is refused for another reason"; cat "$scratch/why"; return 1; }
    done
    echo "PASS: a game cannot do any of the $(ls "$G"/refused/*.cap | wc -l) things in refused/"
}
windward() {
    native "$scratch/sea" $SEA $G/programs/windward.cap $G/programs/windward_same.cap; "$scratch/sea" > "$scratch/sea.txt" || { tail -3 "$scratch/sea.txt"; return 1; }
    grep '^PASS' "$scratch/sea.txt"
    build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$scratch/old" $SEA research/keel-k7/capstan/trace.cap; chmod +x "$scratch/old"
    sed -n 's/^trace //p' "$scratch/sea.txt" > "$scratch/new.txt"; "$scratch/old" 2> /dev/null | head -300 > "$scratch/old.txt"
    cmp "$scratch/new.txt" "$scratch/old.txt"; echo "PASS: and its trace is the one that Enterprize's own program prints, line for line"
    $G/page.sh windward Windward "Windward" "Left and right steer, up and down trim. T tacks, M steers for the mark, H lets the crew trim." $SEA $G/programs/windward.cap > "$scratch/page" 2>&1 || { cat "$scratch/page"; return 1; }
    node $G/web/same.js build/windward.wasm "$scratch/sea.txt"
}
flotsam() {
    native "$scratch/flotsam" $G/programs/flotsam.cap $G/programs/flotsam_plays.cap; "$scratch/flotsam" > "$scratch/flotsam.txt" || { tail -3 "$scratch/flotsam.txt"; return 1; }
    grep '^PASS' "$scratch/flotsam.txt"
    $G/page.sh flotsam Flotsam "Flotsam" "Arrow keys or WASD row the dinghy. Pick up crates and keep clear of the ferries. C changes the view, and dragging looks round." $G/programs/flotsam.cap > "$scratch/page2" 2>&1 || { cat "$scratch/page2"; return 1; }
    node $G/web/same.js build/flotsam.wasm "$scratch/flotsam.txt"
}
# Each on its own, at the same time.
running=; for part in frame refused windward flotsam; do ( set -e; $part ) > "$scratch/$part.said" 2>&1 & running="$running $part:$!"; done
bad=0; for one in $running; do wait "${one#*:}" || { bad=1; echo "FAIL: ${one%%:*}"; }; grep -v '^ok' "$scratch/${one%%:*}.said" || true; done
exit $bad
