# Which files make up each program. Sourced by check.sh and draw.sh; $N is this folder.
# The people are the swan's and so keel-athletes'; the hands and instruments are keel-hands'; the hall is keel-twin's, read from tables. The three together would pass the
# compiler's limit on size, so hands and hall are worked out by programs of their own, which write down what they find.
CONCERT_=$N; N=research/keel-swan; . "$N/sources.sh"; PEOPLE_="$STAGE research/keel-athletes/lib/anyone.cap"; TOLD_=$N/lib/told.cap
N=research/keel-hands; . "$N/sources.sh"; HANDS_=$(printf '%s' "$TURNED $N/lib/slide.cap" | sed 's|research/keel-athletes/lib/putty.cap|research/keel-visage/lib/putty.cap research/keel-athletes/lib/thews.cap research/keel-concert/lib/nobody.cap|'); N=$CONCERT_
PLAYING="$HANDS_ $TOLD_ $N/lib/played.cap $N/lib/playing.cap $N/lib/instruments.cap"
PLAYERS="$PEOPLE_ $N/lib/dress.cap $N/lib/light.cap $N/lib/played.cap"
