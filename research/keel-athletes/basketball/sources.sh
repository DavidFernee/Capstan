# Which files make up each program. Sourced by check.sh; $N is this folder.
KEEPS_=$N; N=research/keel-athletes/netball; . "$N/sources.sh"; NET_=$N; N=$KEEPS_          # netball's lists, whose files this stands on: the ball in the air, passing, catching and people who run
HOOPS="$THINGS $N/lib/court.cap $N/lib/hoop.cap"                                          # the ball, the court and the baskets, with nobody there
REFEREE="$LAWS $N/lib/court.cap $N/lib/laws.cap"                                          # the rules by themselves
HOOPERS="$MATCH $N/lib/court.cap $N/lib/hoop.cap $N/lib/laws.cap $N/lib/squad.cap"          # what players can do, without pictures; netball's match is here for how its people run, reach and see late
GAME="$HOOPERS $N/lib/match.cap"                                                              # and playing
