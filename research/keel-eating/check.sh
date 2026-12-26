#!/bin/sh
# Builds and runs every check of Keel's eating and drinking, four at a time. About three minutes on four cores.     sh research/keel-eating/check.sh
set -e
cd "$(dirname "$0")/../.."; N=research/keel-eating; . "$N/sources.sh"; make -s native; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
build_() { build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$T/$1" $2 "$3" && chmod 700 "$T/$1"; }
build_ pinch "$CHECKING" research/keel-hands/programs/pinch.cap
l=; for p in chews clears sips spoons dinners within; do build_ $p "$CHECKING" "$N/programs/$p.cap" & l="$l $!"; done; for k in $l; do wait $k; done
bad=0
one() { if "$T/$@" > "$T/out.$(echo "$*" | tr " " .)" 2>&1; then echo "ok   $*"; else echo "FAIL $*"; cat "$T/out.$(echo "$*" | tr " " .)"; return 1; fi; }
some() { l=; for w in "$@"; do one $w & l="$l $!"; done; for k in $l; do wait $k || bad=1; done; }
some pinch chews "clears 0 0 1 0" "clears 1 1 1 0"; some "clears 2 1 2 0" "clears 3 0 2 0" "clears 4 1 0 1" "clears 5 0 0 1"
some "sips 0 1 0" "sips 1 0 0" "sips 2 0 0" "sips 3 1 0"; some "sips 0 1 1" "sips 1 0 1" "sips 2 0 1" "sips 3 1 1"; some "sips 4 1 1" "sips 5 0 1" "sips 6 0 1" "sips 7 0 1"
some "spoons 0 1 1 0" "spoons 1 0 1 0" "spoons 2 0 0 0" "spoons 3 1 0 0"; some "spoons 0 0 1 1" "spoons 1 1 1 1" "spoons 2 1 0 1" "spoons 3 0 0 1"
some "dinners 0 0" "dinners 0 1" "dinners 1 0" "dinners 1 1"
# Inside the rules every Keel body is drawn within, sampled every 400 ms.
some "within 0 1 1 0" "within 1 1 1 0" "within 2 1 1 0" "within 3 1 1 1"; some "within 4 0 0 1" "within 5 0 0 1" "within 0 0 0 1"
[ $bad = 0 ] && echo "all passed"; exit $bad
