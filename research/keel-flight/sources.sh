# Which files make up each program. $F is this folder, $N the twins'.
F=research/keel-flight; N=research/keel-twin
FLYING="$N/lib/science/real.cap $F/lib/flying.cap $F/lib/pilot.cap"
MESH="research/keel-k7/lib/materials/materials.cap research/keel-k7/lib/core/noise.cap research/keel-k7/lib/core/mesh.cap"
DIALS="$FLYING $MESH $F/lib/glass.cap $F/lib/dials.cap"
COCKPIT="$DIALS research/keel-k7/lib/core/letters.cap $F/lib/cockpit.cap"
# With the twins' picture-maker, for judging what has been built.
flight_drawing() { . $N/sources.sh; DRAWN="$AIRCRAFT"; for f in $COCKPIT; do case " $DRAWN " in *" $f "*) ;; *) DRAWN="$DRAWN $f";; esac; done; }
# What makes the page's pictures and shapes.
baking() { flight_drawing; BAKING="$DRAWN $F/lib/outside.cap $F/lib/country.cap"; }
# Her sounds.
NOISES="$N/lib/science/real.cap examples/shroud/menus/sound/struck.cap $F/programs/noises.cap"
SORTIE="$DIALS $F/lib/sortie.cap"
# The flight with the twins' hills under it.
hilly() { flight_drawing; HILLY="$DRAWN $F/lib/country.cap $F/lib/sortie.cap"; }
# What becomes of her when she hits something, by the shared physics engine. A program of its own: the engine has a Land too.
P=research/keel-physics/lib
CRASH="$N/lib/science/real.cap $P/number.cap $P/solid.cap $P/body.cap $P/contact.cap $P/solve.cap $P/joint.cap $P/world.cap $P/crumple.cap $F/lib/crash.cap"

# What she sounds like, live.
HEARD="$N/lib/science/real.cap $P/propeller.cap $F/lib/heard.cap"
# The two in her, from the shared people. A program of its own, for it takes minutes and nearly all of Keel's athletes. What only their pictures need is left out.
crew_of() { local was=$N; N=research/keel-athletes; . $N/sources.sh; CREW="$(blind $(without "likeness matches easel outline tape touch scenes sports three ready holding plays moments girths gait png crowd feeling cloth_moving")) $F/programs/crew.cap"; N=$was; }
