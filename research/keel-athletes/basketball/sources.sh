# Which files make up each program. Sourced by check.sh; $N is this folder.
KEEPS_=$N; N=research/keel-athletes/netball; . "$N/sources.sh"; NET_=$N; N=$KEEPS_          # netball's lists, whose files this stands on: the ball in the air, passing, catching and people who run
HOOPS="$THINGS $N/lib/court.cap $N/lib/hoop.cap"                                          # the ball, the court and the baskets, with nobody there
REFEREE="$LAWS $N/lib/court.cap $N/lib/laws.cap"                                          # the rules by themselves
HOOPERS="$MATCH $N/lib/court.cap $N/lib/hoop.cap $N/lib/laws.cap $N/lib/squad.cap"          # what players can do, without pictures; netball's match is here for how its people run, reach and see late
GAME="$HOOPERS $N/lib/match.cap"                                                              # and playing
MOVES="$BODIES $N/lib/court.cap $N/lib/hoop.cap $N/lib/laws.cap $N/lib/squad.cap $N/lib/moves.cap"      # real bodies doing it
case "$MOVES" in *lib/sports.cap*) ;; *) MOVES="$MOVES research/keel-athletes/lib/sports.cap research/keel-athletes/football/moves/bare.cap";; esac   # the jump shot is in the athletes' sports, which netball leaves out
MOVES="$MOVES research/keel-athletes/lib/shuffle.cap"                                          # and going sideways
SKETCHED="$MOVES research/keel-athletes/football/moves/sketch.cap"
PLAYING_=""; for f in $MOVES; do case "$f" in */lib/laws.cap|*/lib/borne.cap) ;; *) PLAYING_="$PLAYING_ $f";; esac; done      # without either referee, and with nobody carried by the bones: with them it is more than the compiler takes
SET="$PLAYING_ research/keel-athletes/football/match/footing.cap $NET_/lib/play.cap $N/lib/play.cap"
SETTLED="$SET research/keel-athletes/football/moves/sketch.cap"
S=research/keel-sport; KEEP_=$N; N=research/keel-twin; . "$S/sources.sh"; N=$KEEP_; ARENA="$SPORT research/keel-athletes/tennis/lib/court.cap research/keel-athletes/tennis/venues/rod_laver.cap $N/lib/court.cap $N/venues/arenas.cap"
CAST="$SET $N/lib/team.cap research/keel-athletes/lib/carry.cap"
