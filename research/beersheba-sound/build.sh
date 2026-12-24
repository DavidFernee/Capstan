#!/bin/sh
# Builds the program and makes the sounds named (0 to 22; none named: all of them) in build/.
#   build.sh [--native] [--check] [NUMBER...]
#   build.sh --test      runs the checks of the libraries (programs/checks.cap)
#     --native   with Capstan's own compiler, no C compiler (Linux x86-64; needs `make native`)
#     --check    builds it both ways, and requires the same file, bit for bit, from each
set -eu
cd "$(dirname "$0")/../.."; N=research/beersheba-sound; mkdir -p "$N/build"; . "$N/sources.sh"; native=0; check=0
while [ $# -gt 0 ]; do case "$1" in --native) native=1; shift ;; --check) check=1; shift ;; --test) bin/capstan build --strict $SOUND "$N/programs/checks.cap" -o "$N/build/checks"; exec "$N/build/checks" ;; *) break ;; esac; done
through_c() { bin/capstan build --strict $SOUND "$N/programs/beersheba.cap" -o "$N/build/beersheba"; }
itself() { build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap --stdlib lib/std -o "$N/build/$1" $SOUND "$N/programs/beersheba.cap"; chmod 700 "$N/build/$1"; }
make_() { python3 -I -S bin/capstan-launch "$N/build/$1" "$N/build/$2" "$3"; }
if [ "$check" = 1 ]; then
    [ $# -gt 0 ] || set -- 5 7 17
    through_c; itself beersheba-native
    for i in "$@"; do make_ beersheba c.wav "$i" >/dev/null; make_ beersheba-native n.wav "$i" >/dev/null; cmp "$N/build/c.wav" "$N/build/n.wav"; echo "PASS: sound $i is the same file from both compilers"; done
    exit 0
fi
if [ "$native" = 1 ]; then itself beersheba; else through_c; fi
[ $# -gt 0 ] || set -- 0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22
for i in "$@"; do make_ beersheba "s$i.wav" "$i"; done
