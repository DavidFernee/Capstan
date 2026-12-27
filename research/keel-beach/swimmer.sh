#!/bin/bash
# Writes swimmer0.body and swimmer1.body for the photographs with people in them (photo's views 5 and 6).    swimmer.sh FOLDER
# About eight minutes. After `make native`. It needs Keel swimming in the sea, research/keel-athletes/swimming/lib/open_water.cap.
set -eu
to=$(cd "${1:?which folder}"; pwd); cd "$(dirname "$0")/../.."; TOP=$PWD; N=research/keel-athletes
if [ ! -f "$N/swimming/lib/open_water.cap" ]; then echo "Keel swimming's lib/open_water.cap is not in this tree: see the top of this file"; exit 1; fi
SEA_=$(N=research/keel-beach; . $N/sources.sh; echo "${SEA/research\/keel-k7\/lib\/core\/mesh.cap/}"); set +u; . $N/sources.sh; set -u; mkdir -p research/keel-beach/build   # $SWIMMERS has the points of mesh.cap already
# A person and the sea together pass the compiler's limit on size: `made` then builds the program without what it never uses.
. research/keel/making.sh
made research/keel-beach/build/swimmer $SWIMMERS $N/lib/sender.cap $SEA_ $N/swimming/lib/shore.cap $N/swimming/lib/open_water.cap research/keel-beach/programs/swimmer.cap
cd research/keel-beach/places
"$TOP/research/keel-beach/build/swimmer" 40 40 0 800 48000 1800 0 > "$to/swimmer0.body" & one=$!
"$TOP/research/keel-beach/build/swimmer" 45 46 6 850 47300 1800 0 > "$to/swimmer1.body" & two=$!
wait $one; wait $two
