# Which files make up each program. Sourced by check.sh and by research/keel/keel; $N is this folder.
TWIN=research/keel-twin
BEACH_K=research/keel-k7/lib
BEACH_BASE="$TWIN/lib/science/real.cap $BEACH_K/materials/materials.cap $BEACH_K/core/noise.cap $BEACH_K/core/mesh.cap"
# The water's optics alone, and the sea that swimmers and divers feel. Neither draws anything.
WATER="$BEACH_BASE $N/lib/optics.cap"
FIGURES="lib/std/text.cap research/keel-athletes/lib/figures.cap"            # reads the map: whole numbers written as text
SEA="$BEACH_BASE $FIGURES $N/lib/place.cap $N/lib/sea.cap"
# Swimmers read from a file, so that they can be put in the photograph.
COMPANY="research/keel-furniture/lib/carved.cap research/keel-furniture/lib/glade.cap $N/lib/company.cap"
# The photograph also needs the twin's sky, ripples and lenses, and Shroud's pixels, but not its own way of following light,
# whose name FEW is glade's too.
beach_photo() { ( N=$TWIN; . "$TWIN/sources.sh"; for f in $DRAWING; do case "$f" in */render/path.cap|*/render/clean.cap|*/render/film.cap|*/render/indoors.cap) ;; *) printf '%s ' "$f";; esac; done ); }
PHOTO="$(beach_photo) $N/lib/optics.cap $FIGURES $N/lib/place.cap $N/lib/sea.cap $COMPANY $N/lib/photo.cap"
