# Which files make up each program. Sourced by check.sh; $N is this folder.
K=research/keel-k7/lib
SCIENCE="$N/lib/science/real.cap $N/lib/science/quantity.cap $N/lib/science/evidence.cap $N/lib/ship/form.cap $N/lib/ship/resistance.cap $N/navy/fleet.cap $N/lib/twin/asset.cap"
TRIAL="$SCIENCE $N/lib/twin/telemetry.cap $N/lib/twin/condition.cap $N/lib/twin/synthetic.cap $N/lib/twin/trial.cap"
# From #1219 and Shroud, Capstan only: meshes, materials and noise; pixels and PNG.
MESH="$K/materials/materials.cap $K/core/noise.cap $K/core/mesh.cap"
PIXELS="lib/shroud/geom.cap lib/shroud/color.cap lib/shroud/path.cap lib/shroud/raster.cap lib/shroud/png.cap"
SHIPS="$SCIENCE $MESH $N/lib/yard/yard.cap $N/lib/yard/fittings.cap $N/navy/ships.cap"
DRAWING="$SHIPS $PIXELS $N/lib/water/sea.cap $N/lib/render/scene.cap $N/lib/render/light.cap $N/lib/render/tree.cap $N/lib/render/heaven.cap $N/lib/render/path.cap"
TEXT="lib/shroud/text.cap lib/shroud/ttf.cap"
SHEETS="$DRAWING $TEXT $N/lib/twin/telemetry.cap $N/lib/twin/condition.cap $N/lib/twin/synthetic.cap $N/lib/twin/trial.cap"
