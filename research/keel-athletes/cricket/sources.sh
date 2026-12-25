# Which files make up each program. Sourced by check.sh and film.sh; $N is this folder.
B_=research/keel-ball/lib; S_="research/keel-k7/lib/materials/materials.cap research/keel-k7/lib/core/noise.cap research/keel-k7/lib/core/mesh.cap research/keel-twin/lib/science/real.cap"
HAPPENS="research/keel-hands/lib/bones.cap $N/lib/tick.cap $B_/balls.cap $N/lib/wicket.cap $N/lib/swing.cap $N/lib/delivery.cap"
LAWS="$S_ $HAPPENS $N/lib/laws.cap"                             # and what it means
WICKET="$S_ $HAPPENS"                                          # what happens: the balls of keel-ball, and the wicket
KEEP_=$N; N=research/keel-athletes; . "$N/sources.sh"; N=$KEEP_
PEOPLE="$PHOTO $HAPPENS $N/lib/drawn.cap $N/lib/batting.cap $N/lib/bowling.cap $N/lib/contact.cap $N/lib/whites.cap"
OVER_=""; for f in $PEOPLE $TRAINING $N/lib/laws.cap $N/lib/over.cap; do case "$f" in */keel-athletes/lib/scenes.cap|*/keel-athletes/lib/matches.cap|*/lib/easel.cap|*/lib/outline.cap|*/lib/anyone.cap|*/cricket/lib/whites.cap) ;; *) OVER_="$OVER_ $f";; esac; done      # two people with their own abilities, playing; without what only pictures need, since all of it together is more than the compiler takes
GROUND_="$PEOPLE research/keel-athletes/lib/carry.cap"                          # and written out for a stadium
SEEN_="$PHOTO $HAPPENS $N/lib/drawn.cap"                       # and what it looks like: Keel's athletes and their camera
