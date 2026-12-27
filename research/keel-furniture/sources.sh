# Which files make up each program. Sourced by check.sh and pictures.sh; $N is this folder.
K=research/keel-k7/lib
MESH="$K/materials/materials.cap $K/core/noise.cap $K/core/mesh.cap"
TIMBERS="research/keel-twin/lib/science/real.cap research/keel-materials/lib/record.cap research/keel-materials/lib/origins.cap research/keel-materials/lib/stuffs.cap research/keel-materials/lib/timbers.cap research/keel-materials/lib/makings.cap research/keel-materials/lib/load.cap research/keel-materials/lib/crosswise.cap"
FURNITURE="$MESH $TIMBERS $N/lib/carved.cap $N/lib/wood.cap $N/lib/maker.cap $N/lib/seats.cap $N/lib/tables.cap $N/lib/storage.cap $N/lib/plans.cap $N/lib/levant.cap $N/lib/stations.cap $N/lib/camp.cap $N/lib/horselines.cap $N/lib/railway.cap $N/lib/wells.cap $N/lib/dressing.cap $N/lib/workshops.cap $N/lib/piano.cap $N/lib/wanted.cap"
PIXELS="lib/shroud/geom.cap lib/shroud/color.cap lib/shroud/path.cap lib/shroud/raster.cap lib/shroud/png.cap"
PICTURES="$FURNITURE $PIXELS $N/lib/grain.cap $N/lib/glade.cap $N/lib/polish.cap $N/lib/room.cap $N/lib/settings.cap $N/lib/workrooms.cap $N/lib/suites.cap $N/lib/darkroom.cap"
# A piano let fall, by Keel's physics: the engine is research/keel-physics, unchanged.
P=research/keel-physics/lib
FALLING="$PICTURES $P/number.cap $P/solid.cap $P/body.cap $P/contact.cap $P/solve.cap $P/joint.cap $P/world.cap $N/lib/street.cap $N/lib/wreck.cap"
# With the horses: furniture set down in their country, and a horse at a table. $T is keel-twin, whose dry-ground renderer draws it.
T=research/keel-twin
MESS="$FURNITURE $N/lib/grain.cap $(N=$T; . $T/sources.sh; for f in $HORSES $T/lib/animal/sitting.cap; do case " $FURNITURE $N/lib/grain.cap " in *" $f "*) ;; *) echo "$f";; esac; done) $N/lib/outdoors.cap $N/lib/mess.cap"
