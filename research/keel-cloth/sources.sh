# Which files make up each program. Sourced by build.sh; $N is this folder. All Capstan.
K=research/keel-k7/lib
BODY="$K/materials/materials.cap $K/core/mesh.cap $K/core/noise.cap $K/core/letters.cap $K/motion/skeleton.cap $K/people/build.cap research/keel-twin/lib/yard/no_made.cap $K/people/names.cap $K/people/person.cap $K/people/face.cap $K/people/hair.cap $K/people/anatomy.cap $K/people/figure.cap $K/people/bare.cap $K/people/covered.cap $K/people/skin.cap $K/people/motion.cap $K/people/expression.cap $K/people/feeling.cap $K/people/guests.cap $K/people/dance.cap"
CLOTH="$BODY $N/lib/fabric.cap $N/lib/finery.cap $N/lib/weather.cap $N/lib/shape.cap $N/lib/cloth.cap"
OUTFIT="$CLOTH $N/lib/wearer.cap $N/lib/bra.cap $N/lib/lower.cap $N/lib/swim.cap $N/lib/outfit.cap $N/lib/gown.cap $N/lib/great_gowns.cap"
PHOTO="$OUTFIT $N/lib/photo.cap"
PIXELS="lib/shroud/geom.cap lib/shroud/color.cap lib/shroud/path.cap lib/shroud/raster.cap lib/shroud/png.cap"
WORDS="lib/shroud/ttf.cap"
UNIFORM="$PHOTO $N/lib/uniform.cap $N/lib/uniform_1917.cap"
DRAWING="$UNIFORM $PIXELS $N/lib/complexion.cap $N/lib/draw.cap $N/lib/easy.cap $N/lib/worn.cap $N/lib/solid.cap $N/lib/astride.cap $N/lib/running.cap $N/lib/laboratory.cap"
