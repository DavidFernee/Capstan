#!/bin/sh
# Makes draw.wasm, First Solo's picture on the shared renderer, as its page loads it:  ./make_draw.sh OUT.wasm      It needs capstanc (make native) and ziglang (pip install ziglang).
set -e
here=$(cd "$(dirname "$0")" && pwd); root=$here/../../..; draw=$root/research/keel-draw; out=$(realpath "$1"); work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
"$root/build/capstanc" build --release -o "$work/made.c" $(ls "$draw"/lib/*.cap | grep -v /exact.cap) "$here/../lib/drawn.cap" "$here/draw_web.cap"
python3 -m ziglang cc -target wasm32-freestanding -O2 -w -fno-stack-protector -nostdlib -I "$draw/web" -DPICTURE="\"$work/made.c\"" -o "$out" "$here/draw_web.c" -Wl,--no-entry,--strip-all -mbulk-memory
