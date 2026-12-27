#!/bin/sh
# Gathers what the bake programs wrote into the files the page loads. Usage: packs.sh FOLDER-OF-BAKED-TEXT OUTPUT-FOLDER
set -eu
P="$(dirname "$0")/pack.py"
# Heads and hats belong to no one act: every man refers to his by name, and each is kept once.
cat "$1"/men-*.txt | grep '^\["hat ' | sort -t, -k1,1 -u > "$1/hats.txt"
for f in "$1"/men-*.txt; do grep -v '^\["hat ' "$f" > "$1/$(basename "$f" | sed 's/^men-/fit-/')"; done
grep '^\["\(mate\|@h[a-z]*",0,0,1,"mate\)' "$1/fit-ward.txt" > "$1/fit-section.txt"
cat "$1"/head-*.txt | grep ' mid",' > "$1/plain.txt"; cat "$1"/head-*.txt | grep -v ' mid",' > "$1/faces.txt"
python3 "$P" "$2/heads.json" "$1/plain.txt" "$1/hats.txt" "$1"/hand-*.txt
python3 "$P" "$2/faces.json" "$1/faces.txt"
python3 "$P" "$2/riders.json" "$1/mob.txt" "$1/own.txt" "$1/fit-ours.txt" "$1/fit-mine.txt"
python3 "$P" "$2/depot.json" "$1/camp.txt" "$1/fit-camp.txt"
python3 "$P" "$2/twelve.json" "$1/twelve.txt"
python3 "$P" "$2/town.json" "$1/town.txt" "$1/fit-theirs.txt"
python3 "$P" "$2/school.json" "$1/school.txt" "$1/wells.txt" "$1/fit-ward.txt" "$1/house.txt"
python3 "$P" "$2/arms.json" "$1/arms.txt" "$1/fit-afoot.txt" "$1/fit-crew.txt"
python3 "$P" "$2/herd.json" "$1/herd-own.txt" "$1/herd-dung.txt"
python3 "$P" "$2/saddled.json" "$1/herd-mob.txt"
python3 "$P" "$2/loose.json" "$1/herd-loose.txt" "$1/herd-flies.txt"
python3 "$P" "$2/cairo.json" "$1/cairo.txt" "$1/fit-cairo.txt"
python3 "$P" "$2/relief.json" "$1/relief.txt"
python3 "$P" "$2/fall.json" "$1/fall.txt"
python3 "$P" "$2/romani.json" "$1/fit-romani.txt" "$1/fit-section.txt"
python3 "$P" "$2/plane.json" "$1/plane.txt"
python3 "$P" "$2/rafa.json" "$1/rafa.txt"
python3 "$P" "$2/gaza.json" "$1/gaza.txt" "$1/fit-gaza.txt"
python3 "$P" "$2/summer.json" "$1/summer.txt" "$1/fit-summer.txt"
grep '^\["\(keeper\|porter\|woman\|cairo officer\)\|^\["@h[a-z]*",0,0,1,"\(keeper\|porter\|woman\|cairo officer\)' "$1/fit-cairo.txt" > "$1/towns.txt"
python3 "$P" "$2/jerusalem.json" "$1/jerusalem.txt" "$1/fit-guard.txt" "$1/towns.txt"
python3 "$P" "$2/jericho.json" "$1/jericho.txt"
