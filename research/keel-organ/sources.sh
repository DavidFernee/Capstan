# Which files make up each program. Sourced by check.sh and play.sh; $N is this folder.
REAL=research/keel-twin/lib/science/real.cap
PIPES="$REAL $N/lib/wind.cap $N/lib/jet.cap $N/lib/flue.cap $N/lib/reed.cap"
ORGAN="$PIPES $N/lib/maker.cap $N/organs/st_pauls.cap $N/organs/st_petri.cap"
PHYSICS=research/keel-physics/lib
PLAYED="$ORGAN $PHYSICS/orchestra/player.cap $PHYSICS/church.cap $N/lib/bellows.cap $N/lib/organ.cap $N/lib/place.cap $N/lib/pieces.cap"
