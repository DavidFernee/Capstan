# What each Keel reef program is built from. Sourced, from the top of the repository, by check.sh and by hand.
REEF=research/keel-reef
N=research/keel-athletes
. "$N/sources.sh"
WATER="$REEF/lib/clear_water.cap"
SEAS="$WATER $REEF/lib/lagoon_sea.cap $REEF/lib/corals.cap $REEF/lib/reef_fish.cap $REEF/lib/reef.cap $REEF/lib/under.cap"
DIVE="$REEF/lib/dive.cap"
BOAT="$REEF/lib/made.cap $REEF/lib/scuba.cap $REEF/lib/liveaboard.cap $REEF/lib/aboard.cap"
GEAR="$REEF/lib/made.cap $REEF/lib/scuba.cap"
# The people are $PEOPLE, from keel-athletes. Together they pass the compiler's size limit, so build with `made` (research/keel/making.sh), which leaves out what is unused.
