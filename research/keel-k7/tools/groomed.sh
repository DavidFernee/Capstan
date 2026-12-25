#!/bin/sh
# The crew's packs with hair grown by research/keel-hair, for a tree that has it and research/keel-cloth (#1279 and #1225; this folder alone does
# without). Run from anywhere after `make native` and build_game.sh, which it finishes: build/crewN.k7 and build/light/crewN.k7 are written again.
set -eu
cd "$(dirname "$0")/../../.."; K=research/keel-k7; test -d research/keel-hair && test -d research/keel-cloth || { echo "no research/keel-hair and research/keel-cloth here"; exit 1; }
H=research/keel-hair/lib; C=research/keel-cloth/lib; L=""
for f in $(cd $K && python3 sources.py pack); do case $f in */plain_hair.cap|*/pack.cap) ;; *) L="$L $f";; esac; done
for f in fabric weather shape cloth wearer outfit; do L="$L $C/$f.cap"; done; for f in fibre curl weathered rod scalp tail style groom catalogue; do L="$L $H/$f.cap"; done
build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o $K/build/groomer $L $K/capstan/groomed.cap $K/capstan/pack.cap; chmod 700 $K/build/groomer
for i in 0 1 2 3 4 5 6 7; do $K/build/groomer crew$i > $K/build/crew$i.k7; $K/build/groomer crew$i light > $K/build/light/crew$i.k7; done
