# Which files make up each program. Sourced by check.sh; $N is research/keel-athletes.
FOR_=$N; N=$N/football; . "$N/sources.sh"; N=$FOR_
SOCCER_="$N/soccer/moves.cap"
BONES_="$MOVES $N/programs/watching.cap $SOCCER_"                                                 # the moves on the bones alone, with nobody lifelike
PLAYERS_="$SOCCER_ $N/soccer/sides.cap $N/soccer/players.cap"
SOCCER_PHOTO_="$(leaving scenes $LEAN_) $PLAYERS_"                                         # lifelike players, photographed
SOCCER_FIGURE_="$(leaving "png touch crowd scenes" $LEAN_) $N/lib/sender.cap $N/lib/carry.cap $PLAYERS_"      # and written out for a stadium
SOCCER_ABLE_="$TRAINING $BYSPORT $N/soccer/squad.cap"                              # what they can do: after $PLAYERS_
SOCCER_SKIN_="$(leaving "touch crowd scenes camera polish raster unpainted oval" $(blind $LEAN_)) $N/lib/shutter.cap $N/lib/sender.cap $N/lib/carry.cap $N/lib/skins.cap $PLAYERS_ $SOCCER_ABLE_"      # one player for a page in a browser to move
CLIPS_="$(undrawn $(leaving "easel outline anyone touch feeling crowd scenes matches viewing" $LEAN_)) $TRAINING $N/lib/sender.cap $N/lib/carriers.cap $N/lib/footwork.cap $N/lib/bearing.cap $N/lib/rising.cap $N/lib/errand.cap $POSSIBLE $SOCCER_ $N/soccer/sides.cap $BYSPORT $N/soccer/squad.cap $N/netball/lib/moving.cap"      # what the players of a game move by, with nobody drawn
CLIPS_="$CLIPS_ $BRAWN $WALKED $AFOOT $N/soccer/strides.cap"
RULES_="$N/soccer/game/sums.cap $N/soccer/game/ball.cap $N/soccer/game/nets.cap $N/soccer/game/play.cap $N/soccer/game/minds.cap $N/soccer/game/drills.cap $N/soccer/game/referee.cap $N/soccer/game/abilities.cap"      # the match, with no bodies
GAME_="$RULES_ $N/soccer/game/acting.cap $N/soccer/game/within.cap $N/soccer/game/live.cap"        # and what a page asks of it
P_=research/keel-physics/lib; BLOWN_="$WHISTLES_ research/keel-athletes/football/game/whistles.cap"      # the whistle, from physics
