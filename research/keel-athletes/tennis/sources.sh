# Which files make up each program. Sourced by check.sh, from the repository's top; $T is this folder. The players come from Keel's athletes and the arena from Keel sport, whose own sources.sh are used.
# The two are never built into one program: they share names.
COURT="$T/lib/court.cap $T/lib/flight.cap $T/lib/strings.cap $T/lib/aim.cap $T/lib/score.cap"
N=research/keel-athletes; . "$N/sources.sh"; PLAYED="$(leaving "touch crowd png" $LEAN_) $N/lib/sender.cap $N/lib/carry.cap $N/lib/matches.cap $COURT $T/lib/strokes.cap $T/lib/clear.cap $T/lib/running.cap $T/lib/rally.cap $T/lib/player.cap $T/lib/cast.cap $T/lib/crew.cap"
MEASURED=""; for f_ in $PLAYED; do case $f_ in */keel-hair/lib/catalogue.cap) MEASURED="$MEASURED $N/lib/plain_hair.cap";; *) MEASURED="$MEASURED $f_";; esac; done      # for checks, which draw nobody and need no styles of hair
SNAPPED="$(leaving "crew" $PLAYED) lib/shroud/png.cap"      # for pictures written out as they are, without the ball crew
S=research/keel-sport; N=research/keel-twin; . "$S/sources.sh"; ARENA="$SPORT $T/lib/court.cap $T/venues/rod_laver.cap"
