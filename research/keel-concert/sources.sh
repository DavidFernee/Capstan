# Which files make up each program. Sourced by check.sh and draw.sh; $N is this folder.
# The people are the swan's and so keel-athletes'; the hands and instruments are keel-hands'; the hall is keel-twin's, read from tables. The three together would pass the
# compiler's limit on size, so hands and hall are worked out by programs of their own, which write down what they find.
CONCERT_=$N; N=research/keel-swan; . "$N/sources.sh"; TOLD_=$N/lib/told.cap
# Of the swan only her light, her stage's cloths, the reader of theatres and the writing down; and of keel-athletes what makes a whole invented person, who plays no games here.
PEOPLE_=""; for f in $PEOPLE; do case "$f" in */sports.cap|*/matches.cap|*/scenes.cap|*/easel.cap|*/outline.cap|*/likeness.cap|*/moves.cap|*/gear.cap|*/plays.cap|*/tape.cap|*/touch.cap|*/oval.cap|*/feeling.cap|*/crowd.cap|*/gait.cap|*/holding.cap|*/three.cap|*/keel-hair/lib/catalogue.cap|*/keel-materials/lib/*) ;; *) PEOPLE_="$PEOPLE_ $f";; esac; done
PEOPLE_="$PEOPLE_ $N/lib/unworn.cap $N/lib/scenery.cap $N/lib/playhouse.cap $TOLD_ $N/lib/told_skin.cap"
N=research/keel-hands; . "$N/sources.sh"; HANDS_=$(printf '%s' "$TURNED $N/lib/slide.cap" | sed 's|research/keel-athletes/lib/putty.cap|research/keel-visage/lib/putty.cap research/keel-athletes/lib/thews.cap research/keel-concert/lib/nobody.cap research/keel-athletes/lib/lungs.cap research/keel-athletes/lib/breath.cap|'); N=$CONCERT_
PLAYING="$HANDS_ $TOLD_ $N/lib/played.cap $N/lib/playing.cap $N/lib/instruments.cap"
PLAYERS="$PEOPLE_ $N/lib/dress.cap $N/lib/light.cap $N/lib/played.cap"
