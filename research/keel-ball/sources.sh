# Which files make up each program. Sourced by check.sh; $N is this folder.
BALL_=$N; N=research/keel-hands; . "$N/sources.sh"; N=$BALL_
BALLS="$RECORDED $N/lib/balls.cap"          # the hands, and how what they do is written down
HELD="$BALLS $N/lib/arm.cap $N/lib/robot_hand.cap $N/lib/held.cap $N/lib/dribble.cap $N/lib/oval.cap $N/lib/fist.cap $N/lib/mark.cap $N/lib/kick.cap $N/lib/bowl.cap $N/lib/record.cap"
