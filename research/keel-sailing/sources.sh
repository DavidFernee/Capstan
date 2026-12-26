# Which files make up each program. Sourced by check.sh; $N is this folder.
REAL="research/keel-twin/lib/science/real.cap"
SAILING="$REAL $N/lib/foils.cap $N/lib/boat.cap $N/lib/fleet.cap $N/lib/sailor.cap $N/lib/watch_on_deck.cap $N/lib/crew_aboard.cap $N/lib/errands.cap"
T="$N/programs/tester.cap"
# People: the athletes' bones and hands and no flesh, for measuring how somebody is placed; then everything it takes to draw them.
body_sources() { local mine=$N; N=research/keel-athletes; . $N/sources.sh; N=$mine; OURS="$N/lib/foils.cap $N/lib/boat.cap $N/lib/fleet.cap $N/lib/sailor.cap $N/lib/berths.cap"; PLACED="$MOVING $OURS"; DRAWN="$(N=research/keel-athletes; without "likeness feeling matches outline easel tape sports touch gait scenes three") $OURS $N/lib/drawn.cap $T"; }
