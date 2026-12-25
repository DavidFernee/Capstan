#!/bin/sh
# scratch build: b.sh OUT program sources...
cd /home/user/ball; N=research/keel-ball; . $N/sources.sh; out=$1; p=$2; eval "set -- \$$3"
/home/user/hands/build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o /tmp/$out "$@" $N/programs/$p.cap && chmod 700 /tmp/$out
