# Which files make up each program. Sourced by check.sh and pictures.sh; $N is this folder.
T=research/keel-twin/lib
# The engine draws nothing and needs nothing that draws: whole-number reals from #1222, and its own three files.
ENGINE="$T/science/real.cap $N/lib/number.cap $N/lib/solid.cap $N/lib/body.cap $N/lib/contact.cap $N/lib/solve.cap $N/lib/world.cap"
TESTS="$ENGINE $N/programs/trials.cap $N/programs/tester.cap"
# Drawing, all from #1219, #1222 and Shroud. Only the pictures need it.
drawing() { P=$N; N=research/keel-twin; . research/keel-twin/sources.sh; PICTURES="$DRAWING $TEXT"; DRAWING_ONLY=$DRAWING; N=$P; . $N/sources.sh; }
DEMOS="$N/lib/number.cap $N/lib/solid.cap $N/lib/body.cap $N/lib/contact.cap $N/lib/solve.cap $N/lib/world.cap $N/programs/trials.cap $N/lib/show.cap $N/programs/scenes.cap"
