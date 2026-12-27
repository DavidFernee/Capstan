# Which files make up each program. Sourced by check.sh and film.sh; $N is this folder.
B_=research/keel-ball/lib; S_="research/keel-k7/lib/materials/materials.cap research/keel-k7/lib/core/noise.cap research/keel-k7/lib/core/mesh.cap research/keel-twin/lib/science/real.cap"
MOVES_="$B_/balls.cap $N/lib/wicket.cap $N/lib/swing.cap $N/lib/delivery.cap $N/lib/outfield.cap"
HAPPENS="research/keel-hands/lib/bones.cap $N/lib/tick.cap $MOVES_"            # bones and tick: the vectors and the step all of it is worked in, which everybody's hands bring as well
LAWS="$S_ $HAPPENS $N/lib/laws.cap"                             # and what it means
WICKET="$S_ $HAPPENS"                                          # what happens: the balls of keel-ball, and the wicket
KEEP_=$N; N=research/keel-athletes; . "$N/sources.sh"; N=$KEEP_
WHO_=""; for f in $LEAN_; do case "$f" in */shroud/png.cap|*/lib/easel.cap|*/lib/outline.cap|*/lib/tape.cap|*/lib/touch.cap|*/lib/feeling.cap|*/lib/crowd.cap|*/keel-athletes/lib/scenes.cap|*/lib/likeness.cap|*/keel-athletes/lib/matches.cap) ;; *) WHO_="$WHO_ $f";; esac; done      # the people, without what cricket never asks of them: all of it together is more than the compiler takes
PEOPLE="$WHO_ $MOVES_ research/keel-athletes/lib/possible.cap $N/lib/drawn.cap $BYSPORT $N/lib/batting.cap $N/lib/bowling.cap $N/lib/whites.cap"
OVER_="$SKILLED $MOVES_ $POSSIBLE $N/lib/batting.cap $N/lib/bowling.cap $BYSPORT $N/lib/cricketer.cap $N/lib/contact.cap $N/lib/laws.cap $N/lib/over.cap"      # two people with their own abilities, playing: how they move, with nobody drawn, so that a whole match is far from what the compiler takes
FIELD_="$OVER_ $N/lib/field.cap $N/lib/plan.cap $N/lib/game.cap"                                  # and with nine more, a field
DRESSED_=""; for f in $PEOPLE research/keel-athletes/lib/sender.cap research/keel-athletes/lib/carry.cap $N/lib/told.cap; do case "$f" in */lib/sports.cap|*/holding/three.cap|*/lib/batting.cap|*/lib/bowling.cap|*/lib/possible.cap) ;; *) DRESSED_="$DRESSED_ $f";; esac; done                             # whoever those numbers tell of, dressed and written out
SEEN_="$WHO_ lib/shroud/png.cap $MOVES_ $N/lib/drawn.cap"                       # and what it looks like: Keel's athletes and their camera
RUNS_="$OVER_ $N/lib/field.cap $N/lib/plan.cap $N/lib/game.cap $N/lib/turning.cap $N/lib/striding.cap $N/lib/fielding.cap $N/lib/running.cap $N/lib/keeping.cap $N/lib/receiving.cap $FOOTWORK $N/lib/catching.cap"          # and running between the wickets
SCENE_="$RUNS_ $N/lib/scene.cap"                                 # everybody in one ball of that game at once
CLEAR_="$SCENE_ research/keel-physics/lib/apart.cap $N/lib/clear.cap"                 # and out of each other
TOLD_="$SCENE_ $N/lib/told.cap"                                 # a ball of that game, told as numbers
