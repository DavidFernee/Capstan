# Which files make up each program. Sourced by check.sh and film.sh; $N is this folder.
B_=research/keel-ball/lib; S_="research/keel-k7/lib/materials/materials.cap research/keel-k7/lib/core/noise.cap research/keel-k7/lib/core/mesh.cap research/keel-twin/lib/science/real.cap"
C_=research/keel-athletes/cricket/lib
THINGS="$S_ research/keel-hands/lib/bones.cap $C_/tick.cap $B_/balls.cap $N/lib/court.cap $N/lib/goal.cap"          # the ball, the court and the posts, with nobody there
LAWS="$S_ research/keel-hands/lib/bones.cap $N/lib/court.cap $N/lib/laws.cap"                                      # the rules by themselves
KEEP_=$N; N=research/keel-athletes; . "$N/sources.sh"; N=$KEEP_
WHO_=""; for f in $LEAN_; do case "$f" in */lib/easel.cap|*/lib/outline.cap|*/lib/anyone.cap|*/lib/touch.cap|*/lib/feeling.cap|*/lib/crowd.cap|*/keel-athletes/lib/sports.cap|*/holding/three.cap|*/keel-athletes/lib/scenes.cap|*/keel-athletes/lib/viewing.cap|*/keel-athletes/lib/matches.cap) ;; *) WHO_="$WHO_ $f";; esac; done      # people, without what netball never asks of them: with everything it is more than the compiler takes
BALL_="$B_/balls.cap $N/lib/court.cap $N/lib/goal.cap $N/lib/laws.cap"
SQUAD_=""; for f in $WHO_ $TRAINING $BALL_ $N/lib/squad.cap; do case "$f" in */keel-athletes/lib/oval.cap|*/shroud/png.cap) ;; *) SQUAD_="$SQUAD_ $f";; esac; done      # what they can do, without pictures
MATCH="$SQUAD_ $N/lib/match.cap"                                                              # and playing
M_=research/keel-athletes/football/moves
BODIES="$WHO_ $TRAINING $BALL_ $N/lib/squad.cap $M_/form.cap $N/lib/moves.cap"                          # and real bodies doing it
TAPED="$MATCH $M_/form.cap $N/lib/moves.cap research/keel-athletes/football/game/gait.cap $N/lib/tape.cap $N/lib/bodies.cap research/keel-athletes/lib/sender.cap $N/lib/moving.cap"      # everybody in a match, moment by moment
FEW_=""; for f in $TAPED; do case "$f" in */training/doing.cap|*/training/breathing.cap|*/training/roles.cap) ;; */keel-hair/lib/catalogue.cap) FEW_="$FEW_ research/keel-athletes/lib/plain_hair.cap";; *) FEW_="$FEW_ $f";; esac; done; TAPED=$FEW_      # nobody is drawn, so no styles of hair: under what the compiler takes
CHECKED="$(undrawn $WHO_ $TRAINING $BALL_) $N/lib/squad.cap $N/lib/match.cap $M_/form.cap $N/lib/moves.cap research/keel-athletes/football/game/gait.cap $N/lib/tape.cap $N/lib/bodies.cap research/keel-athletes/football/match/footing.cap"      # and checks of it, with nobody drawn
MOVED_="$(undrawn $WHO_ $TRAINING $BALL_) $N/lib/squad.cap $M_/form.cap $N/lib/moves.cap"            # the same with nobody drawn
SKETCH="$MOVED_ $M_/sketch.cap"
S=research/keel-sport; KEEP_=$N; N=research/keel-twin; . "$S/sources.sh"; N=$KEEP_; ARENA="$SPORT research/keel-athletes/tennis/lib/court.cap research/keel-athletes/tennis/venues/rod_laver.cap $N/lib/court.cap $N/venues/arena.cap"
PLAY="$BODIES research/keel-athletes/football/match/footing.cap $N/lib/play.cap"
PLAY_="$MOVED_ research/keel-athletes/football/match/footing.cap $N/lib/play.cap"
PLAYED="$PLAY_ research/keel-athletes/football/moves/sketch.cap"
DRESSED_="$(leaving "doing breathing" $(bare $PLAY)) $N/lib/team.cap"                                   # one of them photographed
CAST="$(leaving "doing breathing png oval" $(bare $PLAY)) $N/lib/team.cap research/keel-athletes/lib/sender.cap research/keel-athletes/lib/carry.cap"
