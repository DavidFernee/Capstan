#!/bin/sh
# Gathers what the bake programs wrote into the three files the page loads. Usage: packs.sh FOLDER-OF-BAKED-TEXT OUTPUT-FOLDER
set -eu
pack() { out=$1; shift; { echo '['; cat "$@" | grep -v '^//' ; echo '0]'; } > "$out"; }
pack "$2/riders.json" "$1/mob.txt" "$1/own.txt" "$1/men-ours.txt" "$1/men-mine.txt"
pack "$2/depot.json" "$1/camp.txt" "$1/men-camp.txt"
pack "$2/town.json" "$1/town.txt" "$1/men-theirs.txt"
