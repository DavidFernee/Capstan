# What each Keel reef program is built from. Sourced, from the top of the repository, by check.sh and by hand.
REEF=research/keel-reef
N=research/keel-athletes
. "$N/sources.sh"
WATER="$REEF/lib/clear_water.cap"
SEAS="$WATER $REEF/lib/lagoon_sea.cap $REEF/lib/corals.cap $REEF/lib/reef_fish.cap $REEF/lib/reef.cap $REEF/lib/under.cap"
DIVE="$REEF/lib/dive.cap"
BOAT="$REEF/lib/made.cap $REEF/lib/liveaboard.cap"
GEAR="$REEF/lib/made.cap $REEF/lib/scuba.cap"
# The people without the sports, or the program is larger than the compiler takes; no_sport.cap stands in for what they name.
REEF_PEOPLE="$(without "touch feeling crowd gait outline holding three sports likeness borne tape scenes oval viewing moves gear") $REEF/lib/no_sport.cap"
