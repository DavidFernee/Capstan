#!/bin/bash
# Writes lib/line_table.cap's numbers again.     line_table.sh PROGRAM          PROGRAM is programs/line_learn.cap built with $LINE
set -eu
prog=$(realpath "$1"); cd "$(dirname "$0")"; work=$(mktemp -d); trap 'rm -rf "$work"' EXIT; jobs_=()
for s in "9 40" "14 60" "20 100" "26 120" "32 150" "0 600"; do set -- $s; "$prog" "$1" "$2" >"$work/$1" & jobs_+=($!); done
for j in "${jobs_[@]}"; do wait "$j"; done
sed -i '/^const List<int> \(SIZES_\|WAYS_\|ROWS_\|HEAVES_\)=/d;/^export const int HEAVE_LEAVES=/d' lib/line_table.cap
{ echo 'const List<int> SIZES_=signed_row("9 14 20 26 32");'; echo "const List<int> WAYS_=signed_row(\"$(sed -n 's/^way //p' "$work/20")\");"
  echo "const List<int> ROWS_=signed_row(\"$(for s in 9 14 20 26 32; do sed -n '2p' "$work/$s"; done | tr -d '\n')\");"
  read -r left speed up <"$work/0"; echo "export const int HEAVE_LEAVES=$left;export const int HEAVE_SPEED=$speed;export const int HEAVE_UP=$up;"
  echo "const List<int> HEAVES_=signed_row(\"$(sed -n '2p' "$work/0")\");"; } >>lib/line_table.cap
