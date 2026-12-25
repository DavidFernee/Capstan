# Which files make up each program. Sourced by check.sh and draft.sh; $N is this folder.
# The people are keel-athletes', whose camera gives way here to one that is lit by lamps: lib/limelight has the same names.
SWAN_=$N; N=research/keel-athletes; . "$N/sources.sh"; N=$SWAN_
PEOPLE=$(printf '%s' "$PHOTO" | sed 's|research/keel-athletes/lib/camera.cap|research/keel-swan/lib/limelight.cap research/keel-swan/lib/stagecloth.cap|')
STAGE="$PEOPLE $N/lib/scenery.cap $N/lib/playhouse.cap $N/lib/placed.cap $N/lib/plumage.cap $N/lib/tutu.cap $N/lib/regrown.cap $N/lib/acting.cap $N/lib/headdress.cap $N/lib/dancer.cap $N/lib/keep.cap $N/lib/moods.cap"
