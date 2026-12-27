# Which files make up each program. Sourced by build.sh and check.sh; run from the repository root.
G=research/keel-outback; P=research/keel-physics/lib; K=research/keel-k7/lib
SHAPES="$K/materials/materials.cap $K/core/noise.cap $K/core/mesh.cap"
BODIES="$P/number.cap $P/solid.cap $P/body.cap $P/contact.cap $P/solve.cap $P/joint.cap $P/world.cap $P/vehicle.cap"
RULES="$SHAPES research/keel-twin/lib/science/real.cap $BODIES $G/country.cap $G/valley.cap $G/truck.cap"
PEOPLE="$K/motion/skeleton.cap $K/people/build.cap $K/people/motion.cap $K/people/skin.cap $K/people/expression.cap"
GAME="$RULES $PEOPLE $G/shapes.cap $G/cast.cap $G/ways.cap $G/gaits.cap $G/camp.cap $G/men.cap $G/mission.cap $G/figures.cap $G/heard.cap $G/game.cap"
# What makes the people is not here but in people.sh, which takes Keel's shared people from the commit that people-from names.
