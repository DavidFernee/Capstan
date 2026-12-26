# Which files make up each program. Sourced by check.sh and draft.sh; $N is this folder.
# The people are keel-athletes' as keel-swan carries them; the camera is this folder's lib/daylight, which has the same names as theirs.
STUDIO_=$N; N=research/keel-swan; . "$N/sources.sh"; N=$STUDIO_
CLASS=""; for f in $STAGE; do case "$f" in */limelight.cap) CLASS="$CLASS $N/lib/daylight.cap $N/lib/studiocloth.cap";; */scenery.cap|*/playhouse.cap|*/keep.cap|*/moods.cap|*/placed.cap|*/plumage.cap|*/tutu.cap|*/headdress.cap|*/dancer.cap) ;; *) CLASS="$CLASS $f";; esac; done
CLASS="$CLASS $N/lib/clinging.cap $N/lib/turnout.cap $N/lib/performer.cap $N/lib/kept.cap $N/lib/joiner.cap $N/lib/studio.cap $N/lib/grand.cap $N/lib/shots.cap $N/lib/barre.cap $N/lib/pianist.cap"
