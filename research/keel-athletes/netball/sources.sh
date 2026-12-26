# Which files make up each program. Sourced by check.sh and film.sh; $N is this folder.
B_=research/keel-ball/lib; S_="research/keel-k7/lib/materials/materials.cap research/keel-k7/lib/core/noise.cap research/keel-k7/lib/core/mesh.cap research/keel-twin/lib/science/real.cap"
C_=research/keel-athletes/cricket/lib
THINGS="$S_ research/keel-hands/lib/bones.cap $C_/tick.cap $B_/balls.cap $N/lib/court.cap $N/lib/goal.cap"          # the ball, the court and the posts, with nobody there
LAWS="$S_ research/keel-hands/lib/bones.cap $N/lib/court.cap $N/lib/laws.cap"                                      # the rules by themselves
KEEP_=$N; N=research/keel-athletes; . "$N/sources.sh"; N=$KEEP_
WHO_=""; for f in $LEAN_; do case "$f" in */lib/easel.cap|*/lib/outline.cap|*/lib/anyone.cap|*/lib/touch.cap|*/lib/feeling.cap|*/lib/crowd.cap|*/keel-athletes/lib/sports.cap|*/holding/three.cap|*/keel-athletes/lib/scenes.cap|*/keel-athletes/lib/matches.cap) ;; *) WHO_="$WHO_ $f";; esac; done      # people, without what netball never asks of them: with everything it is more than the compiler takes
BALL_="$B_/balls.cap $N/lib/court.cap $N/lib/goal.cap $N/lib/laws.cap"
SQUAD_=""; for f in $WHO_ $TRAINING $BALL_ $N/lib/squad.cap; do case "$f" in */keel-athletes/lib/oval.cap|*/shroud/png.cap) ;; *) SQUAD_="$SQUAD_ $f";; esac; done      # what they can do, without pictures
MATCH="$SQUAD_ $N/lib/match.cap"                                                              # and playing
M_=research/keel-athletes/football/moves
BODIES="$WHO_ $TRAINING $BALL_ $N/lib/squad.cap $M_/form.cap $N/lib/moves.cap"                          # and real bodies doing it
G_="$WHO_ $TRAINING $BALL_"; A_=research/keel-athletes; F_=$A_/football      # nobody is drawn in what follows, so no skin, hair or clothes: with them it is more than the compiler takes
PLAYS_IN="$N/lib/squad.cap $N/lib/match.cap $M_/form.cap $N/lib/moves.cap $F_/game/gait.cap $N/lib/tape.cap $N/lib/bodies.cap"
TAPED="$(undrawn $G_) $PLAYS_IN $A_/lib/sender.cap $A_/lib/palms.cap $A_/lib/unborne.cap $N/lib/moving.cap"      # everybody in a match, moment by moment
CHECKED="$(undrawn $G_) $PLAYS_IN $F_/match/footing.cap"      # and checks of it
DOES_="$(undrawn $G_) $N/lib/squad.cap $F_/moves/form.cap $N/lib/moves.cap $F_/match/footing.cap $N/lib/play.cap"      # and the drawn plays, checked without drawing them
SKETCH="$BODIES $M_/sketch.cap"
S=research/keel-sport; KEEP_=$N; N=research/keel-twin; . "$S/sources.sh"; N=$KEEP_; ARENA="$SPORT research/keel-athletes/tennis/lib/court.cap research/keel-athletes/tennis/venues/rod_laver.cap $N/lib/court.cap $N/venues/arena.cap"
PLAY="$BODIES research/keel-athletes/football/match/footing.cap $N/lib/play.cap"
PLAYED="$(leaving "breathing roles doing laws" $PLAY) research/keel-athletes/football/moves/sketch.cap"
CAST="$PLAY $N/lib/team.cap research/keel-athletes/lib/sender.cap research/keel-athletes/lib/carry.cap"
CAST=$(leaving "breathing roles doing laws" $CAST)
KEEP_=$N; N=research/keel-athletes; SKINNED="$(blind $CAST) research/keel-athletes/lib/skins.cap"; N=$KEEP_                          # one player for a page to move
