#!/bin/bash
# Writes swimmer0.body and swimmer1.body for the photographs with people in them (photo's views 5 and 6).    swimmer.sh FOLDER
# About eight minutes. After `make native`. It needs Keel swimming in the sea, research/keel-athletes/swimming/lib/open_water.cap,
# which is on the branch claude/project-thread-q66x1g (#1415) until that is joined: run it in a tree that holds both.
set -eu
to=$(cd "${1:?which folder}"; pwd); cd "$(dirname "$0")/../.."; TOP=$PWD; N=research/keel-athletes
if [ ! -f "$N/swimming/lib/open_water.cap" ]; then echo "Keel swimming's lib/open_water.cap is not in this tree: see the top of this file"; exit 1; fi
SEA_=$(N=research/keel-beach; . $N/sources.sh; echo $SEA); set +u; . $N/sources.sh; set -u; mkdir -p research/keel-beach/build
# The compiler takes a program of a certain size: this leaves out what somebody swimming does not use.
build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o research/keel-beach/build/swimmer \
    $(without "touch feeling crowd gait outline three sports likeness tape scenes plays oval holding borne") $N/lib/no_grass.cap \
    $N/training/frame.cap $N/training/able.cap $STROKES $N/swimming/lib/dressed.cap $N/lib/sender.cap \
    $SEA_ $N/swimming/lib/shore.cap $N/swimming/lib/open_water.cap research/keel-beach/programs/swimmer.cap
chmod 700 research/keel-beach/build/swimmer; cd research/keel-beach/places
"$TOP/research/keel-beach/build/swimmer" 40 40 0 800 48000 1800 0 > "$to/swimmer0.body" & one=$!
"$TOP/research/keel-beach/build/swimmer" 45 46 6 850 47300 1800 0 > "$to/swimmer1.body" & two=$!
wait $one; wait $two
