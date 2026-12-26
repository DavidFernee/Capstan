# Which files make up each program. Sourced by check.sh and draw.sh; $N is this folder.
# The people are the swan's and so keel-athletes'; the hands and instruments are keel-hands'; the hall is keel-twin's, read from tables. The three together would pass the
# compiler's limit on size, so hands and hall are worked out by programs of their own, which write down what they find.
CONCERT_=$N; N=research/keel-swan; . "$N/sources.sh"; TOLD_=$N/lib/told.cap
# Of the swan only her light, her stage's cloths, the reader of theatres and the writing down; and of keel-athletes what makes a whole invented person, who plays no games here.
PEOPLE_=""; for f in $PEOPLE; do case "$f" in */sports.cap|*/matches.cap|*/scenes.cap|*/viewing.cap|*/easel.cap|*/outline.cap|*/likeness.cap|*/moves.cap|*/gear.cap|*/plays.cap|*/tape.cap|*/touch.cap|*/oval.cap|*/feeling.cap|*/crowd.cap|*/gait.cap|*/holding.cap|*/three.cap|*/keel-materials/lib/*|*/keel-furniture/lib/maker.cap|*/keel-furniture/lib/room.cap|*/keel-furniture/lib/darkroom.cap|*/keel-furniture/lib/wood.cap|*/keel-furniture/lib/grain.cap) ;; *) PEOPLE_="$PEOPLE_ $f";; esac; done
PEOPLE_="$PEOPLE_ $N/lib/scenery.cap $N/lib/playhouse.cap $TOLD_ $N/lib/told_skin.cap"
N=research/keel-hands; . "$N/sources.sh"; HANDS_="$TURNED $N/lib/slide.cap"; N=$CONCERT_
PLAYING="$HANDS_ $TOLD_ $N/lib/played.cap $N/lib/playing.cap $N/lib/instruments.cap"
PLAYERS="$PEOPLE_ $N/lib/unplayed.cap $N/lib/dress.cap $N/lib/light.cap $N/lib/played.cap"
SEATED="$PLAYERS $N/lib/seated.cap $N/lib/sleeve.cap $N/lib/platform.cap"
# The sound is keel-physics'.
N=research/keel-physics; . "$N/sources.sh"; N=$CONCERT_
HEARD="$T/science/real.cap $LUNGS $CHURCH research/keel-physics/lib/orchestra/strings.cap research/keel-physics/lib/orchestra/reeds.cap $N/lib/echo.cap"
