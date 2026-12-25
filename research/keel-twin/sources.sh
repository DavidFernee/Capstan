# Which files make up each program. Sourced by check.sh; $N is this folder.
K=research/keel-k7/lib
SCIENCE="$N/lib/science/real.cap $N/lib/science/quantity.cap $N/lib/science/evidence.cap $N/lib/ship/form.cap $N/lib/ship/resistance.cap $N/navy/fleet.cap $N/lib/twin/asset.cap"
TRIAL="$SCIENCE $N/lib/twin/telemetry.cap $N/lib/twin/condition.cap $N/lib/twin/synthetic.cap $N/lib/twin/trial.cap"
# From #1219 and Shroud, Capstan only: meshes, materials and noise; pixels and PNG.
MESH="$K/materials/materials.cap $K/core/noise.cap $K/core/mesh.cap"
PIXELS="lib/shroud/geom.cap lib/shroud/color.cap lib/shroud/path.cap lib/shroud/raster.cap lib/shroud/png.cap"
PEOPLE="$K/motion/skeleton.cap $K/people/build.cap $K/people/names.cap $K/people/person.cap $K/people/face.cap $K/people/hair.cap $K/people/anatomy.cap $K/people/figure.cap $K/people/bare.cap $K/people/covered.cap $K/people/skin.cap $K/people/motion.cap $K/people/expression.cap $K/people/feeling.cap"
SHIPS="$SCIENCE $MESH $PEOPLE $N/lib/yard/yard.cap $N/lib/yard/fittings.cap $N/lib/render/coats.cap $N/lib/yard/loft.cap $N/lib/yard/crew.cap $N/navy/ships.cap"
DRAWING="$SHIPS $PIXELS $N/lib/water/sea.cap $N/lib/land/ground.cap $N/lib/render/scene.cap $N/lib/render/light.cap $N/lib/render/tree.cap $N/lib/render/spin.cap $N/lib/render/heaven.cap $N/lib/render/path.cap $N/lib/render/clean.cap"
TEXT="lib/shroud/text.cap lib/shroud/ttf.cap"
SHEETS="$DRAWING $TEXT $N/lib/twin/telemetry.cap $N/lib/twin/condition.cap $N/lib/twin/synthetic.cap $N/lib/twin/trial.cap"
AIRCRAFT="$DRAWING $N/lib/air/flight.cap $N/lib/air/rotor.cap $N/lib/air/whirl.cap $N/lib/air/airframe.cap $N/lib/air/hangar.cap $N/airforce/lightning.cap $N/airforce/types.cap $N/airforce/fleet.cap $N/army/helicopters.cap"
FLIGHT="$AIRCRAFT"
VEHICLES="$DRAWING $N/lib/land/ride.cap $N/lib/land/running.cap $N/lib/land/plates.cap $N/army/vehicles.cap"
AIRCRAFT="$DRAWING $N/lib/air/airframe.cap $N/lib/air/hangar.cap $N/airforce/lightning.cap $N/airforce/types.cap"
FLIGHT="$AIRCRAFT $N/lib/air/flight.cap $N/airforce/fleet.cap"
# Horses: grown from their breed, age and size, and drawn on dry ground.
HORSES="$N/lib/science/real.cap $N/lib/science/quantity.cap $N/lib/science/evidence.cap $MESH $K/motion/skeleton.cap $N/lib/render/coats.cap $N/lib/yard/loft.cap $PIXELS $N/lib/ship/form.cap $N/lib/water/sea.cap $N/lib/render/scene.cap $N/lib/render/light.cap $N/lib/animal/flesh.cap $N/lib/animal/hair.cap $N/lib/animal/relief.cap $N/lib/animal/breed.cap $N/lib/animal/gait.cap $N/lib/animal/nature.cap $N/lib/animal/life.cap $N/lib/animal/horse.cap $N/lib/animal/bolt.cap $N/lib/animal/soft.cap $N/lib/animal/tress.cap $N/lib/animal/body.cap $N/lib/animal/dung.cap $N/lib/render/land.cap $N/lib/animal/tape.cap $N/lib/animal/troop.cap $N/lib/animal/mob.cap $N/lib/animal/charge.cap"
# The sound of their hooves: the horses, and what the ground is made of (keel-materials).
HOOFS="$HORSES research/keel-materials/lib/ground.cap $N/lib/animal/thud.cap $N/lib/animal/crush.cap $N/lib/animal/breath.cap $N/lib/animal/hoofbeat.cap"
# Camels: the horses' flesh, hair, land and a few helpers, and their own skeleton, paces and needs. No troop, tape or charge.
CAMELS="${HORSES%% $N/lib/animal/tape.cap*} $N/lib/camel/kind.cap $N/lib/camel/pace.cap $N/lib/camel/camel.cap $N/lib/camel/hide.cap $N/lib/camel/thirst.cap $N/lib/camel/measure.cap $N/lib/camel/saddle.cap $N/lib/camel/string.cap"
TREAD="$CAMELS research/keel-materials/lib/ground.cap $N/lib/animal/thud.cap $N/lib/camel/tread.cap"
