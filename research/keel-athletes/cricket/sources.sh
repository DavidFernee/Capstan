# Which files make up each program. Sourced by check.sh and film.sh; $N is this folder.
B_=research/keel-ball/lib; S_="research/keel-k7/lib/materials/materials.cap research/keel-k7/lib/core/noise.cap research/keel-k7/lib/core/mesh.cap research/keel-twin/lib/science/real.cap"
MOVES_="$B_/balls.cap $N/lib/wicket.cap $N/lib/swing.cap $N/lib/delivery.cap $N/lib/outfield.cap"
HAPPENS="research/keel-hands/lib/bones.cap $N/lib/tick.cap $MOVES_"            # bones and tick: the vectors and the step all of it is worked in, which everybody's hands bring as well
LAWS="$S_ $HAPPENS $N/lib/laws.cap"                             # and what it means
WICKET="$S_ $HAPPENS"                                          # what happens: the balls of keel-ball, and the wicket
KEEP_=$N; N=research/keel-athletes; . "$N/sources.sh"; N=$KEEP_
WHO_=""; for f in $LEAN_; do case "$f" in */lib/easel.cap|*/lib/outline.cap|*/lib/anyone.cap|*/lib/tape.cap|*/lib/touch.cap|*/lib/feeling.cap|*/lib/crowd.cap|*/keel-athletes/lib/scenes.cap|*/lib/likeness.cap|*/keel-athletes/lib/matches.cap) ;; *) WHO_="$WHO_ $f";; esac; done; WHO_="$WHO_ research/keel-athletes/lib/cap.cap"      # the people, without what cricket never asks of them: all of it together is more than the compiler takes
PEOPLE="$WHO_ $MOVES_ $N/lib/drawn.cap $N/lib/batting.cap $N/lib/bowling.cap $N/lib/contact.cap $N/lib/whites.cap"
OVER_=""; for f in $PEOPLE $TRAINING $N/lib/laws.cap $N/lib/over.cap; do case "$f" in */cricket/lib/whites.cap|*/cricket/lib/drawn.cap|*/keel-athletes/lib/oval.cap|*/shroud/png.cap) ;; *) OVER_="$OVER_ $f";; esac; done      # two people with their own abilities, playing; without what only pictures need, 
KEEP_=$N; N=research/keel-athletes; OVER_=$(blind $OVER_); N=$KEEP_                                 # and no painter: they are played, not drawn
FIELD_="$OVER_ $N/lib/field.cap $N/lib/plan.cap $N/lib/game.cap"; N=research/keel-athletes; FIELD_=$(blind $FIELD_); N=$KEEP_                                 # and with nine more, a field
GROUND_="$PEOPLE research/keel-athletes/lib/sender.cap research/keel-athletes/lib/carry.cap"                          # and written out for a stadium
SEEN_="$WHO_ $MOVES_ $N/lib/drawn.cap"                       # and what it looks like: Keel's athletes and their camera
RUNS_="$OVER_ $N/lib/field.cap $N/lib/plan.cap $N/lib/game.cap $N/lib/fielding.cap $N/lib/running.cap $N/lib/keeping.cap"          # and running between the wickets
RUNS_=$(undrawn $RUNS_)      # nobody is drawn: under what the compiler takes
PLAYED_="$PEOPLE $TRAINING $N/lib/laws.cap $N/lib/over.cap $N/lib/field.cap $N/lib/plan.cap $N/lib/game.cap $N/lib/fielding.cap $N/lib/running.cap $N/lib/keeping.cap research/keel-athletes/lib/sender.cap research/keel-athletes/lib/carry.cap"          # a ball of that game, written out for a stadium
FEW_=""; for f in $PLAYED_; do case "$f" in */shroud/png.cap|*/lib/scenes.cap|*/lib/viewing.cap|*/lib/anyone.cap) ;; */holding/three.cap) FEW_="$FEW_ research/keel-athletes/holding/none.cap";; *) FEW_="$FEW_ $f";; esac; done; KEEP_=$N; N=research/keel-athletes; PLAYED_=$(leaving breathing $(unpicked $(blind $FEW_))); N=$KEEP_      # no picture is made
