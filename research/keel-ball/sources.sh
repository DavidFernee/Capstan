# Which files make up each program. Sourced by check.sh; $N is this folder.
BALL_=$N; N=research/keel-hands; . "$N/sources.sh"; N=$BALL_
BALLS="$SENSE research/keel-hands/lib/bones.cap research/keel-hands/lib/sinews.cap research/keel-hands/lib/living.cap research/keel-hands/lib/will.cap $N/lib/balls.cap"
HELD="$BALLS $N/lib/arm.cap $N/lib/robot_hand.cap $N/lib/held.cap $N/lib/dribble.cap $N/lib/oval.cap $N/lib/bowl.cap $N/lib/record.cap"
