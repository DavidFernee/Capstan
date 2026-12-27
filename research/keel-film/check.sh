#!/bin/sh
# Checks the film maker: films, scripts, acting, what cannot be written, and that the page's own module makes the pictures that the native one does. After `make native` and
# `pip install 'ziglang<0.16'`, from anywhere; about a minute, of which most is the shared renderer (SAME_SCENE=1 keeps the one that is built).
set -eu
cd "$(dirname "$0")/../.."; . research/keel-film/sources.sh; mkdir -p build; scratch=$(mktemp -d build/film.XXXXXX); trap 'rm -rf "$scratch"' EXIT
native() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$out" $GAME_FRAME $GAME_STAGE $FILM "$@" && chmod +x "$out"; }
native "$scratch/checks" $FM/programs/checks.cap; "$scratch/checks" > "$scratch/said.txt" || { grep -v '^PASS\|^SAME' "$scratch/said.txt"; exit 1; }
grep '^PASS' "$scratch/said.txt"
for file in "$FM"/refused/*.cap; do
    want=$(sed -n '1s,^// REFUSED: ,,p' "$file")
    if native "$scratch/no" "$file" > "$scratch/why" 2>&1; then echo "FAIL: $file is accepted"; exit 1; fi
    grep "$file" "$scratch/why" | grep -q "error.*$want" || { echo "FAIL: $file is refused for another reason"; cat "$scratch/why"; exit 1; }
done
echo "PASS: none of the $(ls "$FM"/refused/*.cap | wc -l) things in refused/ can be written"
"$FM/page.sh" > "$scratch/page" 2>&1 || { cat "$scratch/page"; exit 1; }
node "$FM/web/same.js" build/film.wasm "$scratch/said.txt" "$FM/programs/checks.cap"
