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
ABOARD="$K/lib/ships/hull.cap $K/capstan/ships.cap $K/lib/ships/planking.cap $K/lib/core/letters.cap $N/lib/timber.cap research/keel-materials/lib/load.cap research/keel-materials/lib/force.cap research/keel-materials/lib/fasten.cap $N/lib/sprung.cap $N/lib/siding.cap $N/lib/air.cap $N/lib/water.cap $N/lib/hulled.cap $N/lib/holed.cap $N/lib/scarred.cap $N/programs/aground.cap"
ROLLING="$N/programs/rigs.cap $N/lib/rolling.cap"
# The Abrams of #1228 on this engine: the twin's vehicle files, unchanged, and ours.
TWIN=research/keel-twin
ARMY="$TWIN/lib/land/ride.cap $TWIN/lib/land/running.cap $TWIN/lib/land/plates.cap $TWIN/army/vehicles.cap $N/lib/tank.cap"
# The Enterprize at sea: #1219's ship with her rig, #1228's quick renderer, and ours. Without vehicle.cap, whose names #1219's scenes use.
AFLOAT="$N/lib/number.cap $N/lib/solid.cap $N/lib/body.cap $N/lib/contact.cap $N/lib/solve.cap $N/lib/joint.cap $N/lib/world.cap $N/programs/trials.cap $N/lib/air.cap $N/lib/water.cap $N/lib/hulled.cap"
kl() { for i in "$@"; do printf '%s ' "$K/lib/$i.cap"; done; }
RIGGED="$(kl materials/materials core/noise core/mesh core/letters ships/hull ships/planking ships/rigging ships/fittings ships/bell sails/sails) $K/capstan/ships.cap $K/capstan/scenes.cap"
AT_SEA="$T/science/real.cap $T/science/quantity.cap $T/science/evidence.cap $T/ship/form.cap $T/render/coats.cap $T/water/sea.cap $T/render/scene.cap $T/science/roots.cap $T/render/light.cap $AFLOAT $N/lib/running_sea.cap $N/lib/lookout.cap $N/lib/passage.cap"
PIXELS_="lib/shroud/geom.cap lib/shroud/color.cap lib/shroud/path.cap lib/shroud/raster.cap lib/shroud/png.cap"; PEN="$PIXELS_ lib/shroud/text.cap lib/shroud/ttf.cap"
WATER="$(kl materials/materials core/noise core/mesh ships/hull) $K/capstan/ships.cap $(kl physics/rope physics/ship) $N/lib/air.cap $N/lib/water.cap $N/lib/hulled.cap"
# Damage and leaks on that water.
M_=research/keel-materials/lib
HOLED="$N/lib/timber.cap $M_/load.cap $M_/force.cap $M_/fasten.cap $N/lib/sprung.cap $N/lib/siding.cap $N/lib/holed.cap $N/lib/stranding.cap"
# Lying to her lines.
MOORED="$N/lib/tether.cap $N/lib/alongside.cap"
FOOTING="$N/lib/footing.cap"                     # how somebody on their feet is held up and moved: only from under a sole that is down. Needs nothing else
# Trains into trains, cars and buffers, live.
PILEUP="$N/lib/crumple.cap $N/lib/pileup.cap"
ORCHESTRA="$N/lib/orchestra/player.cap $N/lib/orchestra/strings.cap $N/lib/orchestra/reeds.cap $N/lib/orchestra/hall.cap"
PIANO="$ORCHESTRA $N/lib/orchestra/piano.cap"
# The clarinet player's lungs, the same as every Keel body's.
LUNGS="$K/lib/materials/materials.cap $K/lib/core/noise.cap $K/lib/core/mesh.cap research/keel-athletes/lib/lungs.cap $N/lib/orchestra/winded.cap"
CHURCH="$N/lib/orchestra/player.cap $N/lib/church.cap"
WHISTLE="$N/lib/orchestra/player.cap $N/lib/orchestra/hall.cap $N/lib/whistle.cap"
