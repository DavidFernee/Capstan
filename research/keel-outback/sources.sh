# Which files make up each program. Sourced by build.sh and check.sh; run from the repository root.
G=research/keel-outback; P=research/keel-physics/lib; K=research/keel-k7/lib
SHAPES="$K/materials/materials.cap $K/core/noise.cap $K/core/mesh.cap"
BODIES="$P/number.cap $P/solid.cap $P/body.cap $P/contact.cap $P/solve.cap $P/joint.cap $P/world.cap $P/vehicle.cap"
RULES="$SHAPES research/keel-twin/lib/science/real.cap $BODIES $G/country.cap $G/valley.cap $G/truck.cap"
PEOPLE="$K/motion/skeleton.cap $K/people/build.cap $K/people/motion.cap $K/people/skin.cap $K/people/expression.cap"
GAME="$RULES $PEOPLE $G/shapes.cap $G/cast.cap $G/camp.cap $G/men.cap $G/mission.cap $G/figures.cap $G/heard.cap $G/game.cap"
# The people are made by Keel's athletes, whose files these are; what the pictures there need and this does not (their sports, running and scenes) is left out: the compiler takes a program of a certain size.
N_=${N:-}; N=research/keel-athletes; . $N/sources.sh; N=$N_; P=research/keel-physics/lib; K=research/keel-k7/lib
ATHLETES=$(for f in $PHOTO; do case $f in */tape.cap|*/outline.cap|*/gait.cap|*/plays.cap|*/holding/*|*/sports.cap|*/scenes.cap|*/anyone.cap|*/likeness.cap) ;; *) echo "$f" ;; esac; done)
MAKERS="$ATHLETES research/keel-live/bake.cap $G/people.cap $G/kit.cap $G/programs/people.cap"
