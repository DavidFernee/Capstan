# Which files make up each program. Sourced by check.sh; $A is this folder. The meshes, ray tree and pixels are #1219's, #1222's and Shroud's, unchanged.
N=research/keel-twin
. $N/sources.sh
ARMS="$N/lib/science/real.cap $N/lib/science/quantity.cap $N/lib/science/evidence.cap $MESH $K/motion/skeleton.cap $N/lib/render/coats.cap $N/lib/yard/loft.cap $PIXELS $N/lib/ship/form.cap $N/lib/water/sea.cap $N/lib/render/scene.cap $N/lib/science/roots.cap $N/lib/render/light.cap $N/lib/buildings/fabric.cap $N/lib/render/tree.cap $A/lib/smith.cap $A/lib/small.cap $A/lib/machine.cap $A/lib/field.cap $A/lib/moving.cap $A/lib/smoke.cap $A/lib/bench.cap $A/lib/armoury.cap"
# The same with the horses, to prove that the two build as one program: render/tree and the arms, after everything of #1230's.
TOGETHER="$HORSES $N/lib/buildings/fabric.cap $N/lib/render/tree.cap $A/lib/smith.cap $A/lib/small.cap $A/lib/machine.cap $A/lib/field.cap $A/lib/moving.cap $A/lib/smoke.cap $A/lib/bench.cap $A/lib/armoury.cap"
