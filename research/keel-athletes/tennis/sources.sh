# Which files make up each program. Sourced by check.sh, from the repository's top; $T is this folder. The players come from Keel's athletes and the arena from Keel sport, whose own sources.sh are used.
# The two are never built into one program: they share names.
COURT="$T/lib/court.cap $T/lib/flight.cap $T/lib/strings.cap $T/lib/aim.cap $T/lib/score.cap"
N=research/keel-athletes; . "$N/sources.sh"; PLAYED="$(leaving "png crowd three" $LEAN_) $N/holding/none.cap $N/lib/sender.cap $N/lib/carry.cap $N/lib/cap.cap $N/lib/matches.cap $COURT $T/lib/strokes.cap $T/lib/clear.cap $T/lib/running.cap $T/lib/rally.cap $T/lib/player.cap $T/lib/cast.cap $T/lib/crew.cap"; PICTURED="$(leaving "scenes breathing score clear cast crew borne carry sender" $PLAYED) lib/shroud/png.cap"; PLAYED=$(leaving "scenes" $(blind $PLAYED))       # PICTURED: for a program that writes a picture
O=research/keel-cloth/onto; KITTED="$(leaving "no_knit" $PICTURED) $O/knit.cap $O/teamwear.cap $T/lib/kit.cap"       # KITTED: for one whose players wear clothes that hang and swing
S=research/keel-sport; N=research/keel-twin; . "$S/sources.sh"; ARENA="$SPORT $T/lib/court.cap $T/venues/rod_laver.cap"
