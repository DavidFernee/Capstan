# Which files make up each program. Sourced by check.sh; $N is this folder.
FOOT_=$N; N=research/keel-athletes; . "$N/sources.sh"; N=$FOOT_
# Two players in contact, with the physics and no clothes or furniture: together they are more than the compiler takes in one program.
P_=research/keel-physics/lib; A_=research/keel-athletes/lib; K_=research/keel-k7/lib
JOLT="$P_/number.cap $P_/solid.cap $P_/body.cap $P_/contact.cap $P_/solve.cap $P_/joint.cap $P_/world.cap"
BOUTS="$K_/materials/materials.cap $K_/core/noise.cap $K_/core/mesh.cap research/keel-twin/lib/science/real.cap research/keel-furniture/lib/carved.cap lib/shroud/geom.cap lib/shroud/color.cap lib/shroud/path.cap lib/shroud/raster.cap lib/shroud/png.cap $A_/build.cap $A_/rig.cap $A_/thews.cap $A_/moves.cap $A_/limits.cap $A_/plays.cap research/keel-athletes/holding/holding.cap $A_/gait.cap $N/moves/bare.cap $A_/posing.cap $A_/sports.cap $JOLT $N/moves/form.cap $N/moves/play.cap $N/moves/kicks.cap $N/moves/against.cap $N/moves/signals.cap $N/moves/bodies.cap $N/moves/alive.cap $N/moves/tackle.cap $N/moves/bump.cap $N/moves/ruck.cap $N/moves/footy.cap $N/moves/pack.cap $N/moves/sketch.cap"
# The moves alone, on the bones and with no lifelike people: with those, and everything they wear, it is more than the compiler takes.
MOVES=""; for f_ in $BOUTS; do case $f_ in */keel-physics/*|*/moves/bodies.cap|*/moves/alive.cap|*/moves/tackle.cap|*/moves/bump.cap|*/moves/ruck.cap|*/moves/pack.cap) ;; *) MOVES="$MOVES $f_" ;; esac; done; MOVES="$MOVES $N/moves/taken.cap"
TAKES="tackle_front tackle_side tackle_behind ruck_leap ruck_wrestle ruck_throw_in ruck_leap_second ruck_wrestle_second ruck_throw_in_second bump tackle_spill tackle_handball_front tackle_handball_side mark_held mark_spoiled"
# A film of the moves on lifelike people: the match's list without what only the older films need, or it is more than the compiler takes.
N=research/keel-athletes; FILM=""; for f_ in $MATCH_; do case $f_ in */lib/carry.cap|*/lib/matches.cap|*/lib/easel.cap|*/lib/outline.cap) ;; *) FILM="$FILM $f_" ;; esac; done; case "$FILM" in *shroud/png.cap*) ;; *) FILM="$FILM lib/shroud/png.cap" ;; esac; N=$FOOT_
