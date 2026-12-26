# Which files make up each program. Sourced by check.sh; $N is this folder.
K=research/keel-k7/lib
SCIENCE="$N/lib/science/real.cap $N/lib/science/quantity.cap $N/lib/science/evidence.cap $N/lib/ship/form.cap $N/lib/ship/resistance.cap $N/navy/fleet.cap $N/lib/twin/asset.cap"
TRIAL="$SCIENCE $N/lib/twin/telemetry.cap $N/lib/twin/condition.cap $N/lib/twin/synthetic.cap $N/lib/twin/trial.cap"
# From #1219 and Shroud, Capstan only: meshes, materials and noise; pixels and PNG.
MESH="$K/materials/materials.cap $K/core/noise.cap $K/core/mesh.cap"
PIXELS="lib/shroud/geom.cap lib/shroud/color.cap lib/shroud/path.cap lib/shroud/raster.cap lib/shroud/png.cap"
PEOPLE="$K/motion/skeleton.cap $K/people/build.cap $K/people/names.cap $K/people/person.cap $K/people/face.cap $K/people/hair.cap $K/people/anatomy.cap $K/people/figure.cap $K/people/bare.cap $K/people/covered.cap $K/people/skin.cap $K/people/motion.cap $K/people/expression.cap $K/people/feeling.cap"
SHIPS="$SCIENCE $MESH $PEOPLE $N/lib/yard/yard.cap $N/lib/yard/fittings.cap $N/lib/render/coats.cap $N/lib/yard/loft.cap $N/lib/yard/crew.cap $N/navy/ships.cap"
DRAWING="$SHIPS $PIXELS $N/lib/water/sea.cap $N/lib/land/ground.cap $N/lib/render/scene.cap $N/lib/render/light.cap $N/lib/render/tree.cap $N/lib/render/spin.cap $N/lib/render/opening.cap $N/lib/render/heaven.cap $N/lib/render/patina.cap $N/lib/render/path.cap $N/lib/render/clean.cap $N/lib/render/film.cap"
TEXT="lib/shroud/text.cap lib/shroud/ttf.cap"
SHEETS="$DRAWING $TEXT $N/lib/twin/telemetry.cap $N/lib/twin/condition.cap $N/lib/twin/synthetic.cap $N/lib/twin/trial.cap"
AIRCRAFT="$DRAWING $N/lib/air/flight.cap $N/lib/air/rotor.cap $N/lib/air/whirl.cap $N/lib/air/airframe.cap $N/lib/air/undercarriage.cap $N/lib/air/hangar.cap $N/airforce/lightning.cap $N/airforce/types.cap $N/airforce/fleet.cap $N/army/helicopters.cap $N/lib/air/standing.cap $N/airforce/standing.cap $N/army/standing.cap"
FLIGHT="$AIRCRAFT"
VEHICLES="$DRAWING $N/lib/land/ride.cap $N/lib/land/running.cap $N/lib/land/plates.cap $N/army/vehicles.cap"
# Uniforms, from #1225. Its files find one another by $N, so they are named in full here.
O=research/keel-cloth/lib
UNIFORMS="$O/fabric.cap $O/weather.cap $O/shape.cap $O/cloth.cap $O/wearer.cap $O/outfit.cap $O/photo.cap $O/uniform.cap $O/uniform_1917.cap $O/complexion.cap $O/draw.cap"
CREWS="$AIRCRAFT $N/lib/land/dust.cap $N/lib/land/ride.cap $N/lib/land/running.cap $N/lib/land/plates.cap $N/army/vehicles.cap $N/lib/land/boarding.cap $N/lib/land/touching.cap $N/army/boarding.cap $N/airforce/boarding.cap"
DRESSED="$CREWS $UNIFORMS $N/lib/land/dressed.cap $N/army/dress.cap"
# Road vehicles.
ROAD="$DRAWING $N/lib/land/ride.cap $N/lib/land/running.cap $N/lib/land/coachwork.cap $N/lib/land/wheels.cap $N/lib/land/cabin.cap $N/lib/land/motorcar.cap $N/lib/land/enginebay.cap $N/lib/land/duty.cap $N/lib/land/works.cap $N/road/fleet.cap $N/road/shapes.cap $N/road/cars.cap $N/road/working.cap $N/road/engines.cap $N/road/twin.cap"
# The same on the physics engine of research/keel-physics.
PHYSICS=research/keel-physics/lib
MOVING="$ROAD $PHYSICS/number.cap $PHYSICS/solid.cap $PHYSICS/body.cap $PHYSICS/contact.cap $PHYSICS/solve.cap $PHYSICS/joint.cap $PHYSICS/world.cap $PHYSICS/vehicle.cap $PHYSICS/clash.cap $PHYSICS/spilt.cap $PHYSICS/dummy.cap $PHYSICS/seated.cap $N/road/driving.cap $N/road/crashing.cap $N/road/guarding.cap $N/road/breaking.cap $N/road/glazing.cap $N/road/leaking.cap $N/road/seen.cap"
FILMED="$MOVING $TEXT"
