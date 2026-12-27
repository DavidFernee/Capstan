#!/bin/sh
# The newest road and emergency vehicles, written down for web/cars.py.   vehicles.sh TREE OUT
# TREE: a checkout of the branch they are made on, claude/project-thread-drl4c9 (#1412), with a compiler in its build folder. A minute or two.
set -eu
H=$(cd "$(dirname "$0")" && pwd); T=$(cd "$1" && pwd); mkdir -p "$2" "$T/build/racing"; RACE_OUT=$(cd "$2" && pwd); cd "$T"; cp "$H"/*.cap build/racing/
N=research/keel-twin; . $N/sources.sh
made() { p=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$RACE_OUT/$p" "$@" build/racing/written.cap "build/racing/$p.cap"; chmod 700 "$RACE_OUT/$p"; }
made vehicle_down $ROAD; made rescue_down $LIGHT_FLEET
for k in ${KINDS:-0 1 2 3 4 5 6 8 9 10 14 16}; do echo "vehicle_down $k road$k"; done > "$RACE_OUT/list"
for k in 5 6 7; do echo "rescue_down $k rescue$k"; done >> "$RACE_OUT/list"
xargs -P3 -L1 sh -c '"$0/$1" $2 > "$0/$3.txt"' "$RACE_OUT" < "$RACE_OUT/list"
