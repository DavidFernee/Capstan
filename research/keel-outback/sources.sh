# Which files make up each program. Sourced by build.sh and check.sh; run from the repository root.
G=research/keel-outback; P=research/keel-physics/lib; K=research/keel-k7/lib
SHAPES="$K/materials/materials.cap $K/core/noise.cap $K/core/mesh.cap"
BODIES="$P/number.cap $P/solid.cap $P/body.cap $P/contact.cap $P/solve.cap $P/joint.cap $P/world.cap $P/vehicle.cap"
RULES="$SHAPES research/keel-twin/lib/science/real.cap $BODIES $G/valley.cap $G/truck.cap"
GAME="$RULES $G/shapes.cap $G/game.cap"
