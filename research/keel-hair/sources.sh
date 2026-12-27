# Which files make up each program. Sourced by check.sh; run from the repository's root. All Capstan.
N=research/keel-cloth; . research/keel-cloth/sources.sh; N=research/keel-hair; H=research/keel-hair/lib; C=research/keel-cloth/lib
F=research/keel-hair/face
FACES="$F/places.cap $F/view.cap $F/clay.cap $F/bricks.cap $F/ear.cap $F/looks.cap $F/lips.cap $F/muscle.cap $F/face.cap $F/mouth.cap $F/folk.cap $F/skin.cap"
HAIR="$OUTFIT $H/fibre.cap $H/curl.cap $H/weathered.cap $H/rod.cap $H/solid.cap $H/moving.cap $H/proof.cap $H/skies.cap $FACES $H/sculpt.cap $H/skull.cap $H/scalp.cap $H/tail.cap $H/style.cap $H/beard.cap $H/beards.cap $H/groom.cap $H/catalogue.cap $H/ways.cap"
# programs/checks takes UNDRAWN, all but what draws hair, for with that it is more than the native compiler takes in one program. programs/checks_light has the rest.
UNDRAWN="$HAIR ${DRAWING#$OUTFIT}"
DRAWN="$UNDRAWN $H/fibre_light.cap $H/flesh_light.cap $H/draw.cap"
# This library's hair on heads that are not #1219's: what to add after PHOTO of research/keel-athletes, which has its own copy of lib/tail.cap.
ONTO="research/keel-cloth/lib/weather.cap $H/fibre.cap $H/curl.cap $H/weathered.cap $H/rod.cap $H/solid.cap $H/moving.cap $H/skull.cap research/keel-hair/onto/any_head.cap $H/style.cap $H/beard.cap $H/groom.cap $H/catalogue.cap research/keel-hair/onto/athlete.cap research/keel-hair/onto/swings.cap research/keel-hair/onto/face.cap research/keel-hair/onto/picker.cap"
# Not needed to put hair on somebody: more weathers and beards by name, styles by number, and the check that no hair goes through the body, which onto/fits uses.
MORE="$H/skies.cap $H/beards.cap $H/ways.cap $H/proof.cap"
