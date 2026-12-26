# Which files make up each program. Sourced by check.sh and film.sh; $N is this folder.
B_=research/keel-ball/lib; S_="research/keel-k7/lib/materials/materials.cap research/keel-k7/lib/core/noise.cap research/keel-k7/lib/core/mesh.cap research/keel-twin/lib/science/real.cap"
C_=research/keel-athletes/cricket/lib
THINGS="$S_ research/keel-hands/lib/bones.cap $C_/tick.cap $B_/balls.cap $N/lib/court.cap $N/lib/goal.cap"          # the ball, the court and the posts, with nobody there
LAWS="$S_ research/keel-hands/lib/bones.cap $N/lib/court.cap $N/lib/laws.cap"                                      # the rules by themselves
KEEP_=$N; N=research/keel-athletes; . "$N/sources.sh"; N=$KEEP_
WHO_=""; for f in $LEAN_; do case "$f" in */lib/easel.cap|*/lib/outline.cap|*/lib/anyone.cap|*/lib/touch.cap|*/lib/feeling.cap|*/lib/crowd.cap|*/keel-athletes/lib/sports.cap|*/holding/three.cap|*/keel-athletes/lib/scenes.cap|*/keel-athletes/lib/viewing.cap|*/keel-athletes/lib/matches.cap) ;; *) WHO_="$WHO_ $f";; esac; done      # people, without what netball never asks of them: with everything it is more than the compiler takes
BALL_="$B_/balls.cap $N/lib/court.cap $N/lib/goal.cap $N/lib/laws.cap"
SQUAD_="$(undrawn $WHO_ $TRAINING $BALL_) $N/lib/squad.cap"      # what they can do, with nobody drawn
MATCH="$SQUAD_ $N/lib/match.cap"                                                              # and playing
M_=research/keel-athletes/football/moves
BODIES="$SQUAD_ $M_/form.cap $N/lib/moves.cap"                          # and real bodies doing it
OWN_="$N/lib/squad.cap $N/lib/match.cap $M_/form.cap $N/lib/moves.cap research/keel-athletes/lib/footwork.cap $POSSIBLE $N/lib/tape.cap $N/lib/bodies.cap $N/lib/umpires.cap"
TAPED="$(leaving "png settle weather breathing" $(undrawn $WHO_ $TRAINING $BALL_)) research/keel-athletes/lib/carriers.cap $OWN_ research/keel-athletes/lib/sender.cap $N/lib/moving.cap"      # everybody in a match, moment by moment, with nobody drawn
CHECKED="$(leaving "png worn settle weather breathing" $(undrawn $WHO_ $TRAINING $BALL_)) $OWN_ research/keel-athletes/football/match/footing.cap"      # and checks of it
SKETCH="$BODIES $M_/sketch.cap"
DRAWN_="$(leaving "sports three doing breathing oval shuffle easel outline touch feeling crowd scenes" $LEAN_ $TRAINING) $BALL_ $N/lib/squad.cap $M_/form.cap $N/lib/moves.cap"      # the same people as they look: a play has no use for breath, or for how a workout goes
SKINNED="$(leaving "png moves balls goal laws" $(leaving form $DRAWN_)) research/keel-athletes/lib/moves.cap $N/lib/team.cap research/keel-athletes/lib/sender.cap research/keel-athletes/lib/carry.cap"      # one woman by herself
SEEN_="research/keel-athletes/football/match/footing.cap $N/lib/play.cap $N/lib/team.cap $N/lib/cast.cap research/keel-athletes/lib/oval.cap research/keel-athletes/lib/viewing.cap"      # and the four of the play
PHOTOED="$DRAWN_ $SEEN_"; CAST="$(leaving png $DRAWN_) $SEEN_ research/keel-athletes/lib/sender.cap research/keel-athletes/lib/carry.cap"
S=research/keel-sport; KEEP_=$N; N=research/keel-twin; . "$S/sources.sh"; N=$KEEP_; ARENA="$SPORT research/keel-athletes/tennis/lib/court.cap research/keel-athletes/tennis/venues/rod_laver.cap $N/lib/court.cap $N/venues/arena.cap"
PLAY="$BODIES research/keel-athletes/football/match/footing.cap $N/lib/play.cap"
PLAYED="$PLAY research/keel-athletes/football/moves/sketch.cap"
W_=research/keel-physics/lib; K_=research/keel-k7/lib
WHISTLED="research/keel-twin/lib/science/real.cap $K_/materials/materials.cap $K_/core/noise.cap $K_/core/mesh.cap research/keel-athletes/lib/lungs.cap $W_/orchestra/winded.cap $W_/orchestra/player.cap $W_/orchestra/hall.cap $W_/whistle.cap research/keel-athletes/lib/sender.cap"      # the umpires' whistle, by keel-physics
DRILLED="$TAPED $N/lib/drills.cap"      # and at training
JUDGED="$DRILLED"      # whether anybody does what no body can
