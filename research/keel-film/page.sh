#!/bin/sh
# Makes the film maker's page, build/film.html: one file with nothing to fetch but its typefaces. After `make native` and `pip install 'ziglang<0.16'`, from anywhere.
# SAME_SCENE=1 keeps the shared renderer that is built already.
set -eu
cd "$(dirname "$0")/../.."; mkdir -p build; . research/keel-film/sources.sh
build/capstanc build --strict --release --root . -o build/film-page.c $GAME_FRAME $GAME_STAGE $FILM $FM/web/page.cap
python3 -m ziglang cc -target wasm32-wasi -mexec-model=reactor -O2 -w -I research/keel-live -I build '-DFILM="film-page.c"' -o build/film.wasm $FM/web/film.c -Wl,--strip-all -Wl,-z,stack-size=1048576
[ -n "${SAME_SCENE:-}" ] && [ -f build/scene.wasm ] || research/keel-draw/make.sh build/scene.wasm > /dev/null
[ -f "$FM/web/film.html" ] || exit 0
python3 -I - "$FM" <<'P'
import base64, sys
fm = sys.argv[1]
read = lambda path: open(path, encoding="utf-8").read()
packed = lambda path: base64.b64encode(open(path, "rb").read()).decode()
page = read(fm + "/web/film.html")
js = read("research/keel-draw/web/screen.js") + read("research/keel-draw/web/scene.js") + read(fm + "/web/stage.js") + read(fm + "/web/desktop.js") + read(fm + "/web/film.js")
for key, value in (("JS", js), ("SCENE", packed("build/scene.wasm")), ("WASM", packed("build/film.wasm"))): page = page.replace("@" + key + "@", value)
open("build/film.html", "w", encoding="utf-8").write(page)
P
ls -l build/film.html
