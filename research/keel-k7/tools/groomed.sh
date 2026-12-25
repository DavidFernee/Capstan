#!/bin/sh
# The crew's packs with hair grown by research/keel-hair, for a tree that has it and research/keel-cloth (#1279 and #1225; this folder alone does
# without). Run from anywhere after `make native` and build_game.sh, which it finishes: build/crewN.k7 and build/light/crewN.k7 are written again.
set -eu
cd "$(dirname "$0")/../../.."; K=research/keel-k7; test -d research/keel-hair && test -d research/keel-cloth || { echo "no research/keel-hair and research/keel-cloth here"; exit 1; }
H=research/keel-hair/lib; C=research/keel-cloth/lib; L=""
# Two of their files were written against an earlier people library here: clothes now carry what is written on the back, and a finger says which it is.
mkdir -p $K/build/fitted; sed 's/hat_rgb:0},feels/hat_rgb:0,back:new List<string>()},feels/;s/by\/1024,bone);/by\/1024,bone,2);/;s/by\*900\/1024,bone);/by*900\/1024,bone,1);/' $C/wearer.cap > $K/build/fitted/wearer.cap
sed 's/hat_rgb:0}/hat_rgb:0,back:new List<string>()}/' $H/scalp.cap > $K/build/fitted/scalp.cap
for f in $(. $PWD/research/keel-hair/sources.sh; echo $HAIR); do case $f in */wearer.cap|*/scalp.cap) f=$K/build/fitted/${f##*/};; esac; L="$L $f"; done; grep "^export int dies_away" $C/complexion.cap > $K/build/fitted/dies_away.cap; L="$L $K/build/fitted/dies_away.cap"
for f in core/lighten core/letters; do L="$L $K/lib/$f.cap"; done
build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o $K/build/groomer $L $K/capstan/groomed.cap $K/capstan/pack_out.cap $K/capstan/crew_pack.cap; chmod 700 $K/build/groomer
for i in 0 1 2 3 4 5 6 7; do $K/build/groomer crew$i > $K/build/crew$i.k7; $K/build/groomer crew$i light > $K/build/light/crew$i.k7; done
