#!/bin/sh
# A page, in one file with nothing to fetch, from a game on the shared frame.
#   research/keel-game/page.sh NAME KIND "Title" "How it is played" FILES...        makes build/NAME.html
# FILES, the game's own, have `KeelGame<KIND> NAME_game()` and `void NAME_show(KeelGame<KIND>, KeelSketch)`. Needs `make native` and `pip install ziglang`.
set -eu
cd "$(dirname "$0")/../.."; G=research/keel-game; mkdir -p build
name=$1; kind=$2; title=$3; how=$4; shift 4
. $G/sources.sh
sed "s/@KIND@/$kind/g; s/@name@/$name/g" $G/web/page.cap.in > "build/$name-page.cap"
build/capstanc build --strict --release --root . -o "build/$name-page.c" $GAME_FRAME "$@" "build/$name-page.cap"
python3 -m ziglang cc -target wasm32-wasi -mexec-model=reactor -O2 -w -I research/keel-live -I build "-DGAME=\"$name-page.c\"" -o "build/$name.wasm" $G/web/frame.c -Wl,--strip-all -Wl,-z,stack-size=1048576
python3 -I - "$G" "build/$name" "$name" "$title" "$how" <<'P'
import base64, html, sys
g, out, name, title, how = sys.argv[1:]
page = open(g + "/web/page.html", encoding="utf-8").read()
for key, value in (("TITLE", html.escape(title)), ("HOW", html.escape(how)), ("NAME", name), ("JS", open(g + "/web/frame.js", encoding="utf-8").read()), ("WASM", base64.b64encode(open(out + ".wasm", "rb").read()).decode())):
    page = page.replace("@" + key + "@", value)
open(out + ".html", "w", encoding="utf-8").write(page)
P
ls -l "build/$name.html"
