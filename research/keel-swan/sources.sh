# Which files make up each program. Sourced by check.sh and draft.sh; $N is this folder.
# The people are keel-athletes', whose camera gives way here to one that is lit by lamps: lib/limelight has the same names.
SWAN_=$N; N=research/keel-athletes; . "$N/sources.sh"; N=$SWAN_
PEOPLE=$(printf '%s' "$PHOTO" | sed 's|research/keel-athletes/lib/camera.cap|research/keel-swan/lib/limelight.cap research/keel-swan/lib/stagecloth.cap|')
# She plays no games and has no furniture (lib/unworn stands in for their gear), and a program has to stay within the native compiler's limit on size.
DANCES=""; for f in $PEOPLE; do case "$f" in */sports.cap|*/matches.cap|*/scenes.cap|*/viewing.cap|*/easel.cap|*/outline.cap|*/likeness.cap|*/moves.cap|*/gear.cap|*/plays.cap|*/tape.cap|*/touch.cap|*/oval.cap|*/feeling.cap|*/crowd.cap|*/gait.cap|*/holding.cap|*/three.cap|*/keel-hair/lib/catalogue.cap|*/keel-materials/lib/*|*/keel-furniture/lib/maker.cap|*/keel-furniture/lib/room.cap|*/keel-furniture/lib/darkroom.cap|*/keel-furniture/lib/wood.cap|*/keel-furniture/lib/grain.cap) ;; *) DANCES="$DANCES $f";; esac; done
STAGE="$DANCES $N/lib/unworn.cap $N/lib/scenery.cap $N/lib/playhouse.cap $N/lib/placed.cap $N/lib/plumage.cap $N/lib/tutu.cap $N/lib/regrown.cap $N/lib/acting.cap $N/lib/headdress.cap $N/lib/supple.cap $N/lib/carried.cap $N/lib/pointe.cap $N/lib/dancer.cap $N/lib/keep.cap $N/lib/moods.cap"
