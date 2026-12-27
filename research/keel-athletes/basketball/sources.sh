# Which files make up each program. Sourced by check.sh; $N is this folder.
KEEPS_=$N; N=research/keel-athletes/netball; . "$N/sources.sh"; NET_=$N; N=$KEEPS_          # netball's lists, whose files this stands on: the ball in the air, passing, catching and people who run
HOOPS="$THINGS $N/lib/court.cap $N/lib/hoop.cap"                                          # the ball, the court and the baskets, with nobody there
REFEREE="$LAWS $N/lib/court.cap $N/lib/laws.cap"                                          # the rules by themselves
ATHLETES_=research/keel-athletes; MADE_=$ATHLETES_/football/moves; SHOOTS_="$ATHLETES_/lib/sports.cap $N/lib/no_sticks.cap $SHUFFLE"                  # the jump shot is in the athletes' sports, which netball leaves out; and going sideways
OURS_="$N/lib/court.cap $N/lib/hoop.cap $N/lib/laws.cap $N/lib/squad.cap"
# Everybody worked out and nobody drawn: no hair, faces, clothes or pictures. Netball's match is here for how its people run, reach and see late.
WHOM_="$(undrawn $WHO_ $TRAINING $BALL_) $NET_/lib/squad.cap"
HOOPERS="$WHOM_ $NET_/lib/match.cap $OURS_"                                                      # what players can do
GAME="$HOOPERS $N/lib/match.cap"                                                              # and playing
MOVES="$WHOM_ $SHOOTS_ $MADE_/form.cap $NET_/lib/moves.cap $OURS_ $N/lib/holds.cap $N/lib/moves.cap $N/lib/low.cap $ATHLETES_/lib/footwork.cap $ATHLETES_/lib/bearing.cap $ATHLETES_/lib/rising.cap $ATHLETES_/lib/errand.cap"                 # their bodies doing it
STEPS_="$POSSIBLE $ATHLETES_/football/match/footing.cap $NET_/lib/play.cap $N/lib/play.cap $N/lib/dribble.cap"
DRILLED="$MOVES $STEPS_ $N/lib/drills.cap $MADE_/sketch.cap"                      # the training they do
SET="$MOVES $STEPS_"                                                                          # four of them in a drawn play
SKETCHED="$MOVES $MADE_/sketch.cap"
# A stretch of the match with real bodies: how netball moves whoever plays with a ball in the hands, on this court and with what is basketball's own.
PLAYED_OUT="$MOVES $POSSIBLE $NET_/lib/match.cap $N/lib/match.cap $NET_/lib/tape.cap $N/lib/dribble.cap $N/lib/throws.cap $NET_/lib/bodies.cap $NET_/lib/giving_way.cap $N/lib/taped.cap"
PLAYED_TOLD="$PLAYED_OUT lib/std/text.cap $ATHLETES_/lib/figures.cap $MADE_/taken.cap $ATHLETES_/football/game/acted.cap"
PLAYED_SEEN="$PLAYED_OUT $MADE_/sketch.cap"
SETTLED="$SET $MADE_/sketch.cap"
S=research/keel-sport; KEEP_=$N; N=research/keel-twin; . "$S/sources.sh"; N=$KEEP_; ARENA="$SPORT research/keel-athletes/tennis/lib/court.cap research/keel-athletes/tennis/venues/rod_laver.cap $N/lib/court.cap $N/venues/arenas.cap $N/venues/outsides.cap $N/venues/surroundings.cap"
READS_="lib/std/text.cap $ATHLETES_/lib/figures.cap $MADE_/form.cap $MADE_/taken.cap $ATHLETES_/football/game/acted.cap"                       # what somebody does, written down by one program for another to draw
ACTING="$SET lib/std/text.cap $ATHLETES_/lib/figures.cap $MADE_/taken.cap $ATHLETES_/football/game/acted.cap"                                 # who works it out
TRAINED="$ACTING $N/lib/drills.cap"                                              # and who works out a drill
CAST="$(leaving "form gait" $(leaving "doing breathing borne tape likeness" $(bare $WHO_) $TRAINING) $READS_ $NET_/lib/court.cap $NET_/lib/squad.cap $N/lib/court.cap $N/lib/squad.cap $N/lib/team.cap $ATHLETES_/lib/anyone.cap $ATHLETES_/lib/sender.cap $ATHLETES_/lib/carry.cap)"      # and who draws them, whole people
