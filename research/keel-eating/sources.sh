# Which files make up each program. Sourced by check.sh; $N is this folder.
MINE_=$N; N=research/keel-athletes; . "$N/sources.sh"; N=$MINE_
GRIPS="research/keel-hands/lib/pinch.cap research/keel-hands/lib/cupped.cap"      # offered to Keel's hands (#1312)
MEALS="$GRIPS research/keel-visage/lib/chew.cap $N/lib/arms.cap $N/lib/floss.cap $N/lib/reach.cap $N/lib/meal.cap $N/lib/sip.cap $N/lib/served.cap $N/lib/clear.cap"
# People without their matches, scenes, films and crowds: with those the compiler's limit on a program's size is passed.
WITHOUT="$(without "sports tape outline likeness feeling borne scenes anyone holding three touch oval gait")"
EATING="$WITHOUT $MEALS"                          # with pictures
