#!/bin/sh
# Makes scene.wasm, the renderer as a page loads it:  ./make.sh OUT.wasm      It needs capstanc (make native) and ziglang (pip install ziglang).
set -e
here=$(cd "$(dirname "$0")" && pwd); root=$here/../..; out=$(realpath "$1"); work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
"$root/build/capstanc" build --release -o "$work/made.c" $(ls "$here"/lib/*.cap | grep -v /exact.cap) "$here/web/door.cap"
python3 -m ziglang cc -target wasm32-freestanding -O2 -w -fno-stack-protector -nostdlib -I "$here/web" -DSCENE="\"$work/made.c\"" -o "$out" "$here/web/door.c" -Wl,--no-entry,--strip-all -mbulk-memory
