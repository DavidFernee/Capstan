# Which files make up each program. Sourced by check.sh, from the repository's top; $T is this folder. The players come from Keel's athletes and the arena from Keel sport, whose own sources.sh are used.
# The two are never built into one program: they share names.
COURT="$T/lib/court.cap $T/lib/flight.cap $T/lib/strings.cap $T/lib/aim.cap $T/lib/score.cap"
N=research/keel-athletes; . "$N/sources.sh"
# Working out how somebody moves and drawing them are programs apart, with a file between (lib/told): together they are past the compiler's limit on size.
# MEASURED: the strokes, the running and the rally, by the bones, with nobody drawn.
RALLY="$COURT $T/lib/strokes.cap $T/lib/clear.cap $T/lib/running.cap $T/lib/who.cap $T/lib/rally.cap $T/lib/cast.cap"; ROWS="lib/std/text.cap $N/lib/figures.cap $N/football/moves/taken.cap"
MEASURED="$(leaving "sports three" $MOVING) $RALLY $ROWS $POSSIBLE $T/lib/able.cap $T/lib/told.cap"
# KITTED: the players drawn, in clothes that hang and swing (keel-cloth), with nothing that works a rally out.
O=research/keel-cloth/onto; PEOPLE_="$(boatless $(leaving "suit swim_cap crowd feeling three sports plays scenes viewing gait png knit no_knit holding ready moments posing touch" $LEAN_)) $N/lib/no_swimmers.cap"
KITTED="$PEOPLE_ $O/knit.cap $O/teamwear.cap $ROWS $T/lib/court.cap $T/lib/stage.cap $T/lib/who.cap $T/lib/told.cap $T/lib/player.cap $T/lib/kit.cap"
COACHED="$MEASURED $T/lib/drills.cap"                                   # one player and a ball feeder
AGILITY="$MOVING $FOOTWORK $POSSIBLE $DRILLS $T/lib/court.cap $T/lib/agility.cap"      # the spider run, by the shared footwork
CREWED="$MEASURED $T/lib/crew.cap"                                      # the umpire and the ball crew, by the bones too
FIGURED="$(blind $KITTED) $N/lib/sender.cap $N/lib/carry.cap $T/lib/actor.cap"     # for one that writes people out for the arena and draws no picture, in place of $KITTED
S=research/keel-sport; N=research/keel-twin; . "$S/sources.sh"; ARENA="$SPORT $T/lib/court.cap $T/venues/rod_laver.cap"
