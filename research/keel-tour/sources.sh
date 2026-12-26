# Which files make up each program. Sourced by draft.sh and check.sh; $R is this folder.
R=research/keel-tour; S=research/keel-sport; N=research/keel-twin
. research/keel-sport/sources.sh
LAND_="$N/lib/science/sun.cap $S/lib/frame.cap $R/lib/mountain.cap $R/lib/plants.cap $R/lib/village.cap $R/lib/race.cap"
# The mountain and the race by themselves; and with the people, who come with the stadiums' own ways of standing about
TOUR="$TRACING $LAND_"
STAGE="$SPORT $R/lib/mountain.cap $R/lib/plants.cap $R/lib/village.cap $R/lib/race.cap $R/lib/roadside.cap $R/lib/peloton.cap $R/lib/convoy.cap $R/lib/shots.cap"
SENDING="$R/lib/sent.cap"
