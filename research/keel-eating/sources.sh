# Which files make up each program. Sourced by check.sh; $N is this folder.
MINE_=$N; N=research/keel-athletes; . "$N/sources.sh"; N=$MINE_
GRIPS="research/keel-hands/lib/pinch.cap research/keel-hands/lib/cupped.cap research/keel-hands/lib/penned.cap research/keel-hands/lib/guided.cap"      # offered to Keel's hands (#1312)
MEALS="$GRIPS research/keel-visage/lib/chew.cap $N/lib/arms.cap $N/lib/floss.cap $N/lib/reach.cap $N/lib/meal.cap $N/lib/sip.cap $N/lib/spoon.cap $N/lib/dinner.cap $N/lib/clear.cap"
# People without their matches, scenes, films and crowds: with those the compiler's limit on a program's size is passed.
WITHOUT="$(without "sports tape outline likeness feeling borne scenes anyone holding three touch oval gait")"
# With pictures: floss and tumbler, or spoon and bowl. There is no room for both.
leaving() { left_=""; for f in $2; do case " $1 " in *" $(basename "$f" .cap) "*) ;; *) left_="$left_ $f";; esac; done; echo "$left_"; }
EATING="$WITHOUT $(leaving "penned guided spoon dinner" "$MEALS") $N/lib/laid.cap $N/lib/served.cap"
SPOONING="$WITHOUT $(leaving "meal guided dinner" "$MEALS") $N/lib/laid.cap $N/lib/tableware.cap"
# What the checks need: bodies, faces and hands without hair, clothes or anything to photograph.
BARE_=""; for f in $HAIR; do case "$f" in */fibre.cap) ;; *) BARE_="$BARE_ $(basename "$f" .cap)";; esac; done
CHECKING="$(without "sports tape outline likeness feeling borne scenes anyone holding three touch oval gait person tailor shod gear barber tresses tail belly relief person_parts felt $BARE_") $N/lib/bare.cap $MEALS"
