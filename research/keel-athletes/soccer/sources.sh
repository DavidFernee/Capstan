# Which files make up each program. Sourced by check.sh; $N is research/keel-athletes.
FOR_=$N; N=$N/football; . "$N/sources.sh"; N=$FOR_
SOCCER_="$N/soccer/moves.cap"
BONES_="$MOVES $N/programs/watching.cap $SOCCER_"                                                 # the moves on the bones alone, with nobody lifelike
PLAYERS_="$SOCCER_ $N/soccer/players.cap"
SOCCER_PHOTO_="$LEAN_ $PLAYERS_"                                         # lifelike players, photographed
SOCCER_FIGURE_="$(leaving "png touch crowd anyone" $LEAN_) $N/lib/sender.cap $N/lib/carry.cap $PLAYERS_"      # and written out for a stadium
SOCCER_ABLE_="$TRAINING $N/soccer/squad.cap"                              # what they can do: after $PLAYERS_
SOCCER_SKIN_="$(leaving "png touch crowd anyone" $LEAN_) $N/lib/sender.cap $N/lib/carry.cap $N/lib/skins.cap $PLAYERS_ $SOCCER_ABLE_"      # one player for a page in a browser to move
