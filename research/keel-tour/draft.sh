#!/bin/sh
# Builds one of the programs quickly, through C, for looking at while working.   research/keel-tour/draft.sh NAME      after `make native`
set -eu
cd "$(dirname "$0")/../.."; . research/keel-tour/sources.sh; mkdir -p "$R/build"
case $1 in tour_*) parts=$STAGE;; *) parts=$TOUR;; esac
build/capstanc-native build --strict --release --root . -o "$R/build/$1.c" $parts $SENDING "$R/programs/$1.cap"
clang -O2 -march=native -w -Iruntime -o "$R/build/$1" "$R/build/$1.c" -lm -lpthread
