# Which files make up each program. $R is this folder, $N the twins'. Run from the top of the repository.
R=research/keel-carnival; N=research/keel-twin; . $N/sources.sh
# The rides' rules, and what they stand on: the park's railway is drawn and ridden from the same line.
RIDES="$LANDMARKS $N/lib/science/real.cap $R/lib/coaster.cap $R/lib/rides.cap $R/lib/dodgems.cap"
SHAPES="$RIDES $R/lib/fairground.cap $R/lib/stalls.cap $R/lib/ghosttrain.cap $R/lib/gallopers.cap"
# What is modelled in clay is a program by itself, for clay's names and those of the twins' buildings meet.
SPOOKS="$(N=research/keel-furniture; . $N/sources.sh; echo "$MESH $TIMBERS $N/lib/carved.cap $N/lib/wood.cap") research/keel-visage/lib/putty.cap $R/lib/sculpt.cap research/keel-athletes/lib/clay.cap $R/lib/drape.cap $R/lib/spooks.cap"
# The cars parked outside.
CARS_="$ROAD research/keel-k7/lib/core/mesh.cap"
