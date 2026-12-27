# Which files make up each program. Sourced by check.sh; $N is this folder.
K=research/keel-k7/lib
SCIENCE="$N/lib/science/real.cap $N/lib/science/quantity.cap $N/lib/science/evidence.cap $N/lib/ship/form.cap $N/lib/ship/resistance.cap $N/navy/fleet.cap $N/lib/twin/asset.cap"
TRIAL="$SCIENCE $N/lib/twin/telemetry.cap $N/lib/twin/condition.cap $N/lib/twin/synthetic.cap $N/lib/twin/trial.cap"
# From #1219 and Shroud, Capstan only: meshes, materials and noise; pixels and PNG.
MESH="$K/materials/materials.cap $K/core/noise.cap $K/core/mesh.cap"
PIXELS="lib/shroud/geom.cap lib/shroud/color.cap lib/shroud/path.cap lib/shroud/raster.cap lib/shroud/png.cap"
PEOPLE="$K/core/letters.cap $K/motion/skeleton.cap $K/people/build.cap $K/people/made.cap $K/people/made_from.cap $K/people/names.cap $K/people/person.cap $K/people/face.cap $K/people/hair.cap $K/people/anatomy.cap $K/people/figure.cap $K/people/bare.cap $K/people/covered.cap $K/people/skin.cap $K/people/motion.cap $K/people/expression.cap $K/people/feeling.cap"
SHIPS="$SCIENCE $MESH $PEOPLE $N/lib/yard/yard.cap $N/lib/yard/fittings.cap $N/lib/render/coats.cap $N/lib/render/decals.cap $N/lib/yard/loft.cap $N/lib/yard/crew.cap $N/lib/yard/aboard.cap $N/navy/ships.cap"
DRAWING="$SHIPS $PIXELS $N/lib/water/sea.cap $N/lib/land/turf.cap $N/lib/land/ground.cap $N/lib/render/kit.cap $N/lib/render/scene.cap $N/lib/science/roots.cap $N/lib/render/light.cap $N/lib/render/tree.cap $N/lib/render/spin.cap $N/lib/render/estate.cap $N/lib/land/sward.cap $N/lib/buildings/fabric.cap $N/lib/render/opening.cap $N/lib/render/floods.cap $N/lib/render/heaven.cap $N/lib/render/patina.cap $N/lib/render/flame.cap $N/lib/land/groundplan.cap $N/lib/land/airfield.cap $N/lib/render/path.cap $N/lib/render/clean.cap $N/lib/render/indoors.cap $N/lib/render/film.cap"
TEXT="lib/shroud/text.cap lib/shroud/ttf.cap"
SHEETS="$DRAWING $TEXT $N/lib/twin/telemetry.cap $N/lib/twin/condition.cap $N/lib/twin/synthetic.cap $N/lib/twin/trial.cap"
# Horses: grown from their breed, age and size, and drawn on dry ground.
HORSES="$N/lib/science/real.cap $N/lib/science/quantity.cap $N/lib/science/evidence.cap $MESH $K/motion/skeleton.cap $N/lib/render/coats.cap $N/lib/render/decals.cap $N/lib/yard/loft.cap $PIXELS $N/lib/ship/form.cap $N/lib/water/sea.cap $N/lib/render/kit.cap $N/lib/render/scene.cap $N/lib/science/roots.cap $N/lib/render/light.cap $N/lib/animal/flesh.cap $N/lib/animal/hair.cap $N/lib/animal/relief.cap $N/lib/animal/breed.cap $N/lib/animal/gait.cap $N/lib/animal/nature.cap $N/lib/animal/horse.cap $N/lib/animal/soft.cap $N/lib/animal/tress.cap $N/lib/animal/body.cap $N/lib/render/land.cap $N/lib/animal/tape.cap $N/lib/animal/troop.cap $N/lib/animal/mob.cap"
AIRCRAFT="$DRAWING $N/lib/air/flight.cap $N/lib/air/takeoff.cap $N/lib/air/rotor.cap $N/lib/air/whirl.cap $N/lib/air/airframe.cap $N/lib/air/undercarriage.cap $N/lib/air/hangar.cap $N/airforce/lightning.cap $N/airforce/types.cap $N/airforce/built.cap $N/airforce/fleet.cap $N/army/helicopters.cap $N/lib/air/standing.cap $N/airforce/standing.cap $N/army/standing.cap"
# The show itself is kept apart: with it, the uniforms and the vehicles together a program would pass the compiler's limit.
AIRSHOW="$AIRCRAFT $N/lib/air/pose.cap $N/lib/land/portaloo.cap $N/lib/land/showground.cap"
FLIGHT="$AIRSHOW"
VEHICLES="$DRAWING $N/lib/land/ride.cap $N/lib/land/running.cap $N/lib/land/plates.cap $N/army/vehicles.cap"
# Uniforms, from #1225. Its files find one another by $N, so they are named in full here.
O=research/keel-cloth/lib
UNIFORMS="$O/fabric.cap $O/finery.cap $O/weather.cap $O/shape.cap $O/cloth.cap $O/wearer.cap $O/bra.cap $O/lower.cap $O/swim.cap $O/outfit.cap $O/gown.cap $O/great_gowns.cap $O/photo.cap $O/uniform.cap $O/uniform_1917.cap $O/complexion.cap $O/draw.cap"
CREWS="$AIRCRAFT $N/lib/land/dust.cap $N/lib/land/ride.cap $N/lib/land/running.cap $N/lib/land/plates.cap $N/army/vehicles.cap $N/lib/land/boarding.cap $N/lib/land/touching.cap $N/lib/land/able.cap $N/army/boarding.cap $N/airforce/boarding.cap"
ATTIRED="$CREWS $N/lib/land/somebody.cap $N/lib/land/attired.cap"          # whole dressed people, read from the fashion library's tables: none of its files is needed
DRESSED="$CREWS $UNIFORMS $N/lib/land/somebody.cap $N/lib/land/dressed.cap $N/army/dress.cap"
# The compiler takes 250,000 parts to a program, so what somebody getting in never needs is left out: the ships, the F-35A and take-offs, photographs of cloth, and the measuring of joints. The uniforms of 1914 to 1918 are swapped for an empty list.
for f in navy/ships lib/yard/aboard people/made_from lib/land/able airforce/lightning airforce/built lib/air/takeoff lib/photo lib/render/indoors; do DRESSED=$(printf '%s' "$DRESSED" | sed "s| [^ ]*/$f\.cap||g"); done
DRESSED=$(printf '%s' "$DRESSED" | sed "s|[^ ]*/people/made\.cap|$N/lib/yard/no_made.cap|")          # the ship's crew tables are not read here
DRESSED=$(printf '%s' "$DRESSED" | sed "s|[^ ]*/twin/asset\.cap|$N/lib/twin/no_ship.cap|;s| [^ ]*/ship/resistance\.cap||;s| [^ ]*/navy/fleet\.cap||;s|[^ ]*/yard/fittings\.cap|$N/lib/yard/no_fittings.cap|")          # and no ship is afloat
DRESSED=$(printf '%s' "$DRESSED" | sed "s|[^ ]*/uniform_1917\.cap|$N/army/no_campaign.cap|")
DRESSED=$(printf '%s' "$DRESSED" | sed "s|[^ ]*/buildings/fabric\.cap|$N/lib/buildings/no_buildings.cap|")          # and it draws no buildings
DRESSED=$(printf '%s' "$DRESSED" | sed "s|[^ ]*/land/airfield\.cap|$N/lib/land/no_airfield.cap|;s| [^ ]*/land/groundplan\.cap||")          # nor an airfield
# The civil side: airliners and the airports they use. Without the ships' tables, the Air Force and the Army, which it does not need.
CIVIL="$DRAWING $N/lib/air/flight.cap $N/lib/air/rotor.cap $N/lib/air/whirl.cap $N/lib/air/airframe.cap $N/lib/air/undercarriage.cap $N/lib/air/hangar.cap $N/civil/airliners.cap $N/lib/land/airport.cap $N/civil/airports.cap $N/civil/cruise.cap"
CIVIL_SHEET="$CIVIL $TEXT"
# Road vehicles.
KERB_="$N/lib/land/dust.cap $N/lib/land/boarding.cap $N/lib/land/touching.cap $N/lib/land/able.cap $N/lib/land/kerbside.cap $N/lib/land/lids.cap $N/lib/land/walk_on.cap $N/lib/land/climb.cap $N/lib/land/carried.cap $N/road/ways.cap"
ROAD="$DRAWING $N/lib/land/ride.cap $N/lib/land/running.cap $N/lib/land/coachwork.cap $N/lib/land/wheels.cap $N/lib/land/cabin.cap $N/lib/land/motorcar.cap $N/lib/land/duty.cap $N/road/fleet.cap $N/road/shapes.cap $N/road/cars.cap $N/road/working.cap $N/road/twin.cap"
# Emergency vehicles: the same bodies, with parts that move on one another.
RESCUERS="$ROAD $N/lib/render/rounded.cap $N/lib/render/camera.cap $N/lib/render/after_dark.cap $N/lib/land/moving.cap $N/lib/land/bodywork.cap $N/lib/land/gear.cap $N/emergency/engine_parts.cap $N/emergency/rescue.cap $N/emergency/markings.cap $N/emergency/fleet.cap $N/emergency/pose.cap"
# The compiler takes 250,000 parts to a program, so what no emergency vehicle uses is left out: the warships, films, and the road fleet's own working vans.
for f in navy/ships lib/yard/aboard lib/render/film road/cars road/twin road/working; do RESCUERS=$(printf '%s' "$RESCUERS" | sed "s| [^ ]*/$f\.cap||g"); done
CITY_FLEET="$RESCUERS $N/emergency/lorry_diesels.cap $N/emergency/crew.cap $N/emergency/electric.cap $N/emergency/electric_room.cap $N/emergency/trucks.cap $N/emergency/pumper.cap $N/emergency/pumper_works.cap $N/emergency/platform.cap $N/emergency/platform_boom.cap $N/emergency/garage_city.cap"
COUNTRY_FLEET="$RESCUERS $N/emergency/lorry_diesels.cap $N/emergency/crew.cap $N/emergency/trucks.cap $N/emergency/tanker.cap $N/emergency/tanker_works.cap $N/emergency/ses.cap $N/emergency/ses_works.cap $N/emergency/garage_country.cap"
LIGHT_FLEET="$RESCUERS $N/emergency/car_bays.cap $N/emergency/light.cap $N/emergency/car_dash.cap $N/emergency/divvy.cap $N/emergency/patrol.cap $N/emergency/stretcher.cap $N/emergency/ambulance_room.cap $N/emergency/ambulance.cap $N/emergency/helicopter.cap $N/emergency/garage_light.cap"
KERBSIDE="$ROAD $KERB_"          # people at a car's doors
# How materials behave, from the materials library: record, sources, the materials, loads, pairs, and what time and damp do.
M_=research/keel-materials/lib
STUFFS_="$M_/record.cap $M_/origins.cap $M_/stuffs.cap $M_/timbers.cap $M_/makings.cap $M_/load.cap $M_/crosswise.cap $M_/pairs.cap $M_/change.cap $M_/force.cap"
AGES_="$M_/fasten.cap $M_/wall.cap $M_/arch.cap $M_/chimney.cap $M_/damp.cap"     # and what the years do to them
# What stands in the rooms of Beersheba, from the furniture library.
F_=research/keel-furniture/lib
FURNITURE_="$F_/carved.cap $F_/wood.cap $F_/maker.cap $F_/seats.cap $F_/tables.cap $F_/storage.cap $F_/plans.cap $F_/levant.cap $F_/stations.cap $F_/camp.cap $F_/horselines.cap $F_/railway.cap $F_/wells.cap $F_/dressing.cap $F_/workshops.cap $F_/piano.cap $F_/wanted.cap $F_/suites.cap"
# The parts of buildings; the town of Beersheba, furnished; and the buildings of Victoria, with the experiments.
# Each program is given only what it uses, because the compiler allows a program so many parts of speech (250,000) and no more.
# Buildings are drawn without the ships and their crews: only the shape of a hull, which the light and the sea ask for.
HOUSE_DRAWING_="$N/lib/science/real.cap $N/lib/science/quantity.cap $N/lib/science/evidence.cap $N/lib/ship/form.cap $MESH $PIXELS $N/lib/render/coats.cap $N/lib/render/decals.cap $N/lib/yard/loft.cap $N/lib/water/sea.cap $N/lib/land/turf.cap $N/lib/land/ground.cap $N/lib/render/kit.cap $N/lib/render/scene.cap $N/lib/science/roots.cap $N/lib/render/light.cap $N/lib/render/tree.cap $N/lib/render/spin.cap $N/lib/render/patina.cap $N/lib/render/flame.cap $N/lib/land/groundplan.cap $N/lib/land/airfield.cap $N/lib/render/estate.cap $N/lib/land/sward.cap $N/lib/buildings/fabric.cap $N/lib/render/floods.cap $N/lib/render/heaven.cap $N/lib/render/path.cap $N/lib/render/clean.cap $N/lib/render/indoors.cap"
PARTS_="$HOUSE_DRAWING_ $N/lib/science/sun.cap $N/lib/buildings/builder.cap $N/lib/buildings/rooms.cap $N/lib/buildings/kit.cap $N/lib/buildings/round.cap $N/lib/buildings/walk.cap $N/lib/buildings/statics.cap"
TOWN="$PARTS_ $STUFFS_ $FURNITURE_ $N/history/furnished.cap $N/history/beersheba.cap"
VICTORIA="$PARTS_ $STUFFS_ $N/lib/buildings/strength.cap $N/victoria/exhibition.cap $N/victoria/shot_tower.cap $N/victoria/lighthouse.cap $N/victoria/cottage.cap $N/victoria/scots.cap $N/victoria/terrace.cap $N/victoria/bank.cap $N/victoria/station.cap $N/victoria/stick_shed.cap $N/victoria/mill.cap $N/lib/buildings/civic.cap $N/lib/buildings/church.cap $N/victoria/churches.cap $N/lib/buildings/row_house.cap $N/victoria/terraces.cap $N/lib/buildings/passage_house.cap $N/lib/buildings/schoolroom.cap $N/victoria/schools.cap $N/victoria/hotels.cap $N/victoria/homesteads.cap $N/lib/buildings/shop_house.cap $N/victoria/shops.cap $N/lib/buildings/office_front.cap $N/victoria/post_offices.cap $N/victoria/banks.cap $N/victoria/beechworth.cap $N/victoria/port_town_hall.cap $N/lib/buildings/station_house.cap $N/victoria/stations.cap $N/victoria/north_melbourne.cap $N/victoria/more_churches.cap"
# The great places on the Register, drawn by hand. A program of their own, because the others fill one already.
GREAT="$PARTS_ $STUFFS_ $N/lib/buildings/aisled.cap $N/victoria/st_patricks.cap $N/victoria/reading_room.cap $N/victoria/shrine.cap $N/victoria/st_pauls.cap $N/lib/buildings/civic.cap $N/lib/buildings/orders.cap $N/lib/buildings/fronts.cap $N/victoria/flinders_street.cap $N/victoria/parliament_house.cap $N/victoria/melbourne_town_hall.cap $N/victoria/general_post_office.cap $N/victoria/old_treasury.cap $N/victoria/state_library.cap $N/victoria/government_house.cap $N/victoria/princes_bridge.cap $N/victoria/royal_arcade.cap $N/victoria/manchester_unity.cap $N/victoria/nicholas_building.cap $N/victoria/rialto.cap $N/victoria/melbourne_gaol.cap"
# More of the great places, in a third program for the same reason.
LANDMARKS="$PARTS_ $STUFFS_ $N/lib/buildings/civic.cap $N/lib/buildings/orders.cap $N/lib/buildings/fronts.cap $N/lib/buildings/scenic.cap $N/victoria/luna_park.cap $N/victoria/coops_tower.cap $N/victoria/customs_house.cap"
OLD="$VICTORIA $AGES_"
