#!/bin/sh
# A page, in one file with nothing to fetch, from a game on the shared frame.
#   research/keel-game/page.sh NAME KIND "Title" "How it is played" FILES...        makes build/NAME.html
# FILES, the game's own, have `KeelGame<KIND> NAME_game()` and `void NAME_show(KeelGame<KIND>, KeelSketch)`. If they also have `bool NAME_forms(KeelStage)` and
# `void NAME_stage(KeelGame<KIND>, KeelStage)`, the page draws them with the shared renderer (research/keel-draw) where the browser can, and the sketch gives only the words.
# SKY='{sun:[..],..}' sets its weather. PEOPLE='1200:folder/5281 ...' puts shared light people on the page (research/keel-people's lay.py: 5281.klp and its two pictures). Needs `make native` and `pip install ziglang`.
set -eu
cd "$(dirname "$0")/../.."; G=research/keel-game; mkdir -p build
name=$1; kind=$2; title=$3; how=$4; shift 4
. $G/sources.sh
stage=; scene=; for f in "$@"; do if grep -q "void ${name}_stage(" "$f"; then stage=-DSTAGE; fi; done
if [ "$stage" ]; then GAME_FRAME="$GAME_FRAME $GAME_STAGE"; keep='s,/[*][-+][*]/,,g'; scene=build/scene.wasm; research/keel-draw/make.sh $scene > /dev/null; else keep='\,^/[*][+][*]/$,,\,^/[*]-[*]/$,d; s,/[*][+][*]/.*/[*]-[*]/,,'; fi
sed "s/@KIND@/$kind/g; s/@name@/$name/g; $keep" $G/web/page.cap.in > "build/$name-page.cap"
build/capstanc build --strict --release --root . -o "build/$name-page.c" $GAME_FRAME "$@" "build/$name-page.cap"
python3 -m ziglang cc -target wasm32-wasi -mexec-model=reactor -O2 -w -I research/keel-live -I build $stage "-DGAME=\"$name-page.c\"" -o "build/$name.wasm" $G/web/frame.c -Wl,--strip-all -Wl,-z,stack-size=1048576
python3 -I - "$G" "build/$name" "$name" "$title" "$how" "$scene" "${SKY:-{\}}" "${PEOPLE:-}" <<'P'
import base64, html, sys
g, out, name, title, how, scene, sky, people = sys.argv[1:]
page = open(g + "/web/page.html", encoding="utf-8").read()
read = lambda path: open(path, encoding="utf-8").read()
packed = lambda path: base64.b64encode(open(path, "rb").read()).decode()
drawing = "".join(read("research/keel-draw/web/" + f) for f in ("screen.js", "scene.js")) if scene else ""
for key, value in (("TITLE", html.escape(title)), ("HOW", html.escape(how)), ("NAME", name), ("JS", drawing + read(g + "/web/frame.js")), ("SKY", sky), ("PEOPLE", "[" + ",".join("[%d,%s]" % (int(key), ",".join("'" + packed(at + end) + "'" for end in (".klp", ".webp", "-slope.webp"))) for key, at in (p.split(":", 1) for p in people.split())) + "]"), ("SCENE", packed(scene) if scene else ""), ("WASM", packed(out + ".wasm"))):
    page = page.replace("@" + key + "@", value)
open(out + ".html", "w", encoding="utf-8").write(page)
P
ls -l "build/$name.html"
