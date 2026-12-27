#!/bin/sh
# Builds the studio's programs and measures how one dancer moves through the whole class.
#   research/keel-studio/check.sh          after `make native`, from anywhere; making the dancer takes some minutes
# They are built through C (draft.sh): with the native compiler's own runtime added, the people and their clothes are a little over its limit of 250,000 parts.
# Not built here: practise, missed, record and minuet_sound, which need the hands library of #1312 (and, for the sound, #1247): see sound.sh.
set -eu
cd "$(dirname "$0")"; for p in make room cloth pose scene film motion within lesson led heads casting say; do ./draft.sh "$p"; echo "$p builds"; done
mkdir -p build/check; cd build/check; ../motion 3 1500 0 28000 0 > moved.txt; python3 -I ../../programs/motion.py moved.txt
