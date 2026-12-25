# Which files make up each program. Sourced by check.sh; $N is this folder.
K=research/keel-k7/lib
SCIENCE="$N/lib/science/real.cap $N/lib/science/quantity.cap $N/lib/science/evidence.cap $N/lib/ship/form.cap $N/lib/ship/resistance.cap $N/navy/fleet.cap $N/lib/twin/asset.cap"
TRIAL="$SCIENCE $N/lib/twin/telemetry.cap $N/lib/twin/condition.cap $N/lib/twin/synthetic.cap $N/lib/twin/trial.cap"
# From #1219 and Shroud, Capstan only: meshes, materials and noise; pixels and PNG.
MESH="$K/materials/materials.cap $K/core/noise.cap $K/core/mesh.cap"
PIXELS="lib/shroud/geom.cap lib/shroud/color.cap lib/shroud/path.cap lib/shroud/raster.cap lib/shroud/png.cap"
PEOPLE="$K/motion/skeleton.cap $K/people/build.cap $K/people/names.cap $K/people/person.cap $K/people/face.cap $K/people/hair.cap $K/people/anatomy.cap $K/people/figure.cap $K/people/bare.cap $K/people/covered.cap $K/people/skin.cap $K/people/motion.cap $K/people/expression.cap $K/people/feeling.cap"
SHIPS="$SCIENCE $MESH $PEOPLE $N/lib/yard/yard.cap $N/lib/yard/fittings.cap $N/lib/render/coats.cap $N/lib/yard/loft.cap $N/lib/yard/crew.cap $N/navy/ships.cap"
DRAWING="$SHIPS $PIXELS $N/lib/water/sea.cap $N/lib/land/ground.cap $N/lib/render/scene.cap $N/lib/render/light.cap $N/lib/render/tree.cap $N/lib/render/spin.cap $N/lib/render/estate.cap $N/lib/buildings/fabric.cap $N/lib/render/heaven.cap $N/lib/render/path.cap $N/lib/render/clean.cap"
TEXT="lib/shroud/text.cap lib/shroud/ttf.cap"
SHEETS="$DRAWING $TEXT $N/lib/twin/telemetry.cap $N/lib/twin/condition.cap $N/lib/twin/synthetic.cap $N/lib/twin/trial.cap"
AIRCRAFT="$DRAWING $N/lib/air/flight.cap $N/lib/air/rotor.cap $N/lib/air/whirl.cap $N/lib/air/airframe.cap $N/lib/air/hangar.cap $N/airforce/lightning.cap $N/airforce/types.cap $N/airforce/fleet.cap $N/army/helicopters.cap"
FLIGHT="$AIRCRAFT"
VEHICLES="$DRAWING $N/lib/land/ride.cap $N/lib/land/running.cap $N/lib/land/plates.cap $N/army/vehicles.cap"
# How materials behave, from the materials library: record, sources, the materials, loads, pairs, and what time and damp do.
M_=research/keel-materials/lib
STUFFS_="$M_/record.cap $M_/origins.cap $M_/stuffs.cap $M_/timbers.cap $M_/makings.cap $M_/load.cap $M_/crosswise.cap $M_/pairs.cap $M_/change.cap $M_/force.cap"
AGES_="$M_/fasten.cap $M_/wall.cap $M_/arch.cap $M_/chimney.cap $M_/damp.cap"     # and what the years do to them
# What stands in the rooms of Beersheba, from the furniture library.
F_=research/keel-furniture/lib
FURNITURE_="$F_/carved.cap $F_/wood.cap $F_/maker.cap $F_/seats.cap $F_/tables.cap $F_/storage.cap $F_/levant.cap $F_/stations.cap $F_/wanted.cap $F_/suites.cap"
# The parts of buildings; the town of Beersheba, furnished; and the buildings of Victoria, with the experiments.
# Each program is given only what it uses, because the compiler allows a program so many parts of speech (250,000) and no more.
# Buildings are drawn without the ships and their crews: only the shape of a hull, which the light and the sea ask for.
HOUSE_DRAWING_="$N/lib/science/real.cap $N/lib/science/quantity.cap $N/lib/science/evidence.cap $N/lib/ship/form.cap $MESH $PIXELS $N/lib/render/coats.cap $N/lib/water/sea.cap $N/lib/land/ground.cap $N/lib/render/scene.cap $N/lib/render/light.cap $N/lib/render/tree.cap $N/lib/render/spin.cap $N/lib/render/estate.cap $N/lib/buildings/fabric.cap $N/lib/render/heaven.cap $N/lib/render/path.cap $N/lib/render/clean.cap"
PARTS_="$HOUSE_DRAWING_ $N/lib/science/sun.cap $N/lib/buildings/builder.cap $N/lib/buildings/rooms.cap $N/lib/buildings/kit.cap $N/lib/buildings/round.cap $N/lib/buildings/walk.cap $N/lib/buildings/statics.cap"
TOWN="$PARTS_ $STUFFS_ $FURNITURE_ $N/history/furnished.cap $N/history/beersheba.cap"
VICTORIA="$PARTS_ $STUFFS_ $N/lib/buildings/strength.cap $N/victoria/exhibition.cap $N/victoria/shot_tower.cap $N/victoria/lighthouse.cap $N/victoria/cottage.cap $N/victoria/scots.cap $N/victoria/terrace.cap $N/victoria/bank.cap $N/victoria/station.cap $N/victoria/stick_shed.cap $N/victoria/mill.cap $N/lib/buildings/civic.cap $N/lib/buildings/church.cap $N/victoria/churches.cap $N/lib/buildings/row_house.cap $N/victoria/terraces.cap $N/lib/buildings/passage_house.cap $N/lib/buildings/schoolroom.cap $N/victoria/schools.cap $N/victoria/hotels.cap $N/victoria/homesteads.cap $N/lib/buildings/shop_house.cap $N/victoria/shops.cap $N/lib/buildings/office_front.cap $N/victoria/post_offices.cap $N/victoria/banks.cap $N/victoria/beechworth.cap $N/victoria/port_town_hall.cap $N/lib/buildings/station_house.cap $N/victoria/stations.cap $N/victoria/north_melbourne.cap $N/victoria/more_churches.cap"
OLD="$VICTORIA $AGES_"
# Melbourne's metropolitan railway: carriages, track, stations, and the tables that describe them.
RAIL="$DRAWING $N/lib/science/sun.cap $N/lib/buildings/builder.cap $N/lib/rail/stock.cap $N/lib/rail/way.cap $N/metro/fleet.cap $N/metro/stations.cap $N/metro/flinders.cap $N/lib/rail/halt.cap $N/lib/buildings/walk.cap"
