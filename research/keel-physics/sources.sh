# Which files make up each program. Sourced by check.sh and pictures.sh; $N is this folder.
T=research/keel-twin/lib
# The engine draws nothing and needs nothing that draws: whole-number reals from #1222, and its own three files.
ENGINE="$T/science/real.cap $N/lib/number.cap $N/lib/solid.cap $N/lib/body.cap $N/lib/contact.cap $N/lib/solve.cap $N/lib/joint.cap $N/lib/world.cap $N/lib/vehicle.cap"
TESTS="$ENGINE $N/programs/trials.cap $N/programs/tester.cap"
# Drawing, all from #1219, #1222 and Shroud. Only the pictures need it.
drawing() { P=$N; N=research/keel-twin; . research/keel-twin/sources.sh; PICTURES="$DRAWING $TEXT"; DRAWING_ONLY=$DRAWING; N=$P; . $N/sources.sh; }
DEMOS="$N/lib/number.cap $N/lib/solid.cap $N/lib/body.cap $N/lib/contact.cap $N/lib/solve.cap $N/lib/joint.cap $N/lib/world.cap $N/lib/vehicle.cap $N/programs/trials.cap $N/lib/show.cap $N/programs/scenes.cap"
# Damage to a planked ship. SHIP is the shape of #1219's hull, which the damage is worked out on; ABOARD is what draws it.
K=research/keel-k7
SHIP="$K/lib/materials/materials.cap $K/lib/core/noise.cap $K/lib/core/mesh.cap $K/lib/ships/hull.cap $K/capstan/ships.cap $N/lib/timber.cap research/keel-materials/lib/load.cap research/keel-materials/lib/force.cap research/keel-materials/lib/fasten.cap $N/lib/sprung.cap $N/lib/siding.cap"
ABOARD="$K/lib/ships/hull.cap $K/capstan/ships.cap $K/lib/ships/planking.cap $K/lib/core/letters.cap $N/lib/timber.cap research/keel-materials/lib/load.cap research/keel-materials/lib/force.cap research/keel-materials/lib/fasten.cap $N/lib/sprung.cap $N/lib/siding.cap $N/lib/scarred.cap $N/programs/aground.cap"
# Cars that crumple against each other, walls and posts, live; and the twelve staged crashes they are compared with.
CLASHES="$N/lib/clash.cap $N/programs/staged.cap"
# And seventy side impacts and two rear ones, on the same.
SIDED="$N/programs/sided.cap"
# Trains into trains, cars and buffers, live.
PILEUP="$N/lib/crumple.cap $N/lib/pileup.cap"
ORCHESTRA="$N/lib/orchestra/player.cap $N/lib/orchestra/strings.cap $N/lib/orchestra/reeds.cap $N/lib/orchestra/hall.cap $N/lib/orchestra/echo.cap"
PIANO="$ORCHESTRA $N/lib/orchestra/piano.cap"
LINES_="$N/lib/orchestra/lines.cap"                                                               # reading what the hands did, and writing sound
# The clarinet player's lungs, the same as every Keel body's.
LUNGS="$K/lib/materials/materials.cap $K/lib/core/noise.cap $K/lib/core/mesh.cap research/keel-athletes/lib/lungs.cap $N/lib/orchestra/winded.cap"
CHURCH="$N/lib/orchestra/player.cap $N/lib/church.cap"
WHISTLE="$N/lib/orchestra/player.cap $N/lib/orchestra/hall.cap $N/lib/whistle.cap"
ROLLING="$N/programs/rigs.cap $N/lib/rolling.cap"
# The Abrams of #1228 on this engine: the twin's vehicle files, unchanged, and ours.
TWIN=research/keel-twin
ARMY="$TWIN/lib/land/ride.cap $TWIN/lib/land/running.cap $TWIN/lib/land/plates.cap $TWIN/army/vehicles.cap $N/lib/tank.cap"
PLASH="$K/lib/materials/materials.cap $K/lib/core/noise.cap $K/lib/core/mesh.cap $K/lib/physics/bubbles.cap $N/lib/plash.cap"      # broken water, from its bubbles
