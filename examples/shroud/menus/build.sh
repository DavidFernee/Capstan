#!/bin/sh
# Three game menus for a browser: build/menus.html, one file with nothing to fetch. Capstan to C by capstanc (make build/capstanc), C to
# WebAssembly by Zig's compiler (pip install ziglang).
set -eu
cd "$(dirname "$0")/../../.."; M=examples/shroud/menus; mkdir -p build
for m in ${1:-cell map panel}; do
  ./build/capstanc build --strict -o build/menu-$m.c lib/shroud/geom.cap lib/shroud/relief.cap lib/shroud/stage.cap $M/show.cap $M/$m.cap $M/web/page.cap
  python3 -m ziglang cc -target wasm32-wasi -mexec-model=reactor -O2 -w -I $M/web -I build -DMENU="\"menu-$m.c\"" -o build/menu-$m.wasm $M/web/menu.c -Wl,--strip-all
done
[ -n "${1:-}" ] || python3 -I $M/web/page.py $M/web build build/menus.html
