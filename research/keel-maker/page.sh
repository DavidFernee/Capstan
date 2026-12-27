#!/bin/sh
# Makes the maker's page, build/maker.html: one file with nothing to fetch but its typefaces. After `make native` and `pip install ziglang`, from anywhere.
set -eu
cd "$(dirname "$0")/../.."; mkdir -p build; . research/keel-maker/sources.sh
build/capstanc build --strict --release --root . -o build/maker-page.c $GAME_FRAME $GAME_STAGE $GAME_MAKER $MK/web/page.cap
python3 -m ziglang cc -target wasm32-wasi -mexec-model=reactor -O2 -w -I research/keel-live -I build -DSTAGE '-DGAME="maker-page.c"' -o build/maker.wasm $MK/web/maker.c -Wl,--strip-all -Wl,-z,stack-size=1048576
[ -n "${SAME_SCENE:-}" ] && [ -f build/scene.wasm ] || research/keel-draw/make.sh build/scene.wasm > /dev/null
python3 -I - "$MK" <<'P'
import base64, sys
mk = sys.argv[1]
read = lambda path: open(path, encoding="utf-8").read()
packed = lambda path: base64.b64encode(open(path, "rb").read()).decode()
page = read(mk + "/web/maker.html")
js = read("research/keel-draw/web/screen.js") + read("research/keel-draw/web/scene.js") + read(mk + "/web/maker.js")
for key, value in (("JS", js), ("SCENE", packed("build/scene.wasm")), ("WASM", packed("build/maker.wasm"))): page = page.replace("@" + key + "@", value)
open("build/maker.html", "w", encoding="utf-8").write(page)
P
ls -l build/maker.html
