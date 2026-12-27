#!/bin/sh
# From Keel's hands to a sound file, as quickly as this computer can: every player at once, each on its own core, in one room, added up.
#   research/keel-physics/play.sh OUT.wav FILE.txt [FILE.txt ...]     from anywhere, after `make native`
# FILE.txt is a violin's or a clarinet's rows, or a piano's events; which, its first line says. With a piano, the others stand by it, as in a recital.
# A string quartet:  play.sh OUT.wav first=A.txt second=B.txt viola=C.txt cello=D.txt     each on that instrument and in that seat; fewer will do. A quintet's second cello: cello2=E.txt
# With clang or gcc at hand the programs are made through C, which plays about twice as fast and gives the same sound to the last bit.
set -eu
[ $# -ge 2 ] || { sed -n 3p "$0"; exit 2; }
out=$(realpath -m "$1"); shift; files=; for f in "$@"; do seat=; case "$f" in first=*|second=*|viola=*|cello=*|cello2=*) seat="${f%%=*}="; f=${f#*=};; esac; files="$files $seat$(realpath "$f")"; done
cd "$(dirname "$0")/../.."; N=research/keel-physics; B=$N/build/play; mkdir -p "$B"; . "$N/sources.sh"
make_() { p=$1; shift; new=1; if [ -x "$B/$p" ]; then new=; for s in "$@"; do if [ "$s" -nt "$B/$p" ]; then new=1; fi; done; fi; if [ -z "$new" ]; then return; fi
    cc=$(command -v clang || command -v gcc || true)
    if [ -n "$cc" ]; then build/capstanc build --release --strict -o "$B/$p.c" "$@"; "$cc" -O3 -w -I runtime -o "$B/$p" "$B/$p.c" -lm -lpthread
    else build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$B/$p" "$@"; fi; chmod 700 "$B/$p"; }
make_ rows_sound $T/science/real.cap $LUNGS $ORCHESTRA $LINES_ "$N/programs/rows_sound.cap"
make_ piano_sound $T/science/real.cap $PIANO $LINES_ "$N/programs/piano_sound.cap"
place=; for f in $files; do if head -n 1 "${f#*=}" | grep -q '^piano '; then place="all recital"; fi; done
# Copied first: a program here is let into the one folder its file lies in, and not every shared drive allows that.
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT; jobs=; i=0; mkdir "$t/in"
for f in $files; do at=$place; case "$f" in first=*|second=*|viola=*|cello=*|cello2=*) at="all ${f%%=*}"; f=${f#*=};; esac; cp "$f" "$t/in/$i.rows"; f="$t/in/$i.rows"; p=rows_sound; if head -n 1 "$f" | grep -q '^piano '; then p=piano_sound; fi; python3 bin/capstan-launch "$B/$p" "$f" $at > "$t/$i.txt" & jobs="$jobs $!"; i=$((i + 1)); done
for j in $jobs; do wait "$j"; done
python3 -I "$N/adds.py" "$out" "$t"/*.txt
