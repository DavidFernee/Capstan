# Which files make up each program. $R is this folder, $N the twins'. Run from the top of the repository.
R=research/keel-carnival; N=research/keel-twin; . $N/sources.sh
# The rides' rules, and what they stand on: the park's railway is drawn and ridden from the same line.
RIDES="$LANDMARKS $N/lib/science/real.cap $R/lib/coaster.cap $R/lib/rides.cap $R/lib/dodgems.cap"
SHAPES="$RIDES $R/lib/fairground.cap $R/lib/stalls.cap $R/lib/town.cap $R/lib/gallopers.cap"
