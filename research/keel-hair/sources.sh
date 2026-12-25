# Which files make up each program. Sourced by check.sh; run from the repository's root. All Capstan.
N=research/keel-cloth; . research/keel-cloth/sources.sh; N=research/keel-hair; H=research/keel-hair/lib; C=research/keel-cloth/lib
HAIR="$OUTFIT $H/fibre.cap $H/curl.cap $H/weathered.cap $H/rod.cap $H/solid.cap $H/scalp.cap $H/tail.cap $H/style.cap $H/beard.cap $H/groom.cap $H/catalogue.cap"
DRAWN="$HAIR ${DRAWING#$OUTFIT} $H/fibre_light.cap $H/draw.cap"
