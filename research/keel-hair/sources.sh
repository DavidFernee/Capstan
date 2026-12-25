# Which files make up each program. Sourced by check.sh; run from the repository's root. All Capstan.
N=research/keel-cloth; . research/keel-cloth/sources.sh; N=research/keel-hair; H=research/keel-hair/lib; C=research/keel-cloth/lib
F=research/keel-hair/face
FACES="$F/places.cap $F/view.cap $F/clay.cap $F/bricks.cap $F/ear.cap $F/looks.cap $F/lips.cap $F/muscle.cap $F/face.cap $F/mouth.cap $F/folk.cap $F/skin.cap"
HAIR="$OUTFIT $H/fibre.cap $H/curl.cap $H/weathered.cap $H/rod.cap $H/solid.cap $FACES $H/sculpt.cap $H/scalp.cap $H/tail.cap $H/style.cap $H/beard.cap $H/groom.cap $H/catalogue.cap"
DRAWN="$HAIR ${DRAWING#$OUTFIT} $H/fibre_light.cap $H/flesh_light.cap $H/draw.cap"
