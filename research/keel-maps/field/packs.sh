#!/bin/sh
# Gathers what the bake programs wrote into the files the page loads. Usage: packs.sh FOLDER-OF-BAKED-TEXT OUTPUT-FOLDER
set -eu
P="$(dirname "$0")/pack.py"
python3 "$P" "$2/riders.json" "$1/mob.txt" "$1/own.txt" "$1/men-ours.txt" "$1/men-mine.txt"
python3 "$P" "$2/depot.json" "$1/camp.txt" "$1/men-camp.txt"
python3 "$P" "$2/twelve.json" "$1/twelve.txt"
python3 "$P" "$2/town.json" "$1/town.txt" "$1/men-theirs.txt"
python3 "$P" "$2/arms.json" "$1/arms.txt" "$1/men-afoot.txt" "$1/men-crew.txt"
python3 "$P" "$2/herd.json" "$1/herd-own.txt" "$1/herd-dung.txt"
python3 "$P" "$2/saddled.json" "$1/herd-mob.txt"
python3 "$P" "$2/loose.json" "$1/herd-loose.txt" "$1/herd-flies.txt"
python3 "$P" "$2/cairo.json" "$1/cairo.txt" "$1/men-cairo.txt"
python3 "$P" "$2/fall.json" "$1/fall.txt"
python3 "$P" "$2/romani.json" "$1/men-romani.txt" "$1/men-section.txt"
python3 "$P" "$2/plane.json" "$1/plane.txt"
python3 "$P" "$2/rafa.json" "$1/rafa.txt"
python3 "$P" "$2/gaza.json" "$1/gaza.txt" "$1/men-gaza.txt"
python3 "$P" "$2/summer.json" "$1/summer.txt" "$1/men-summer.txt"
