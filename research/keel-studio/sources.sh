# Which files make up each program. Sourced by check.sh and draft.sh; $N is this folder.
# The people are keel-athletes', but for what they never use here; what any dancer needs besides is keel-swan's; the camera is this folder's lib/daylight, which has the same names as theirs.
STUDIO_=$N; N=research/keel-athletes; . "$N/sources.sh"; N=$STUDIO_; S_=research/keel-swan/lib
CLASS=""; for f in $(without "sports scenes viewing outline likeness gear plays tape touch oval feeling crowd holding three"); do case "$f" in */lib/camera.cap) CLASS="$CLASS $N/lib/daylight.cap $S_/stagecloth.cap $N/lib/studiocloth.cap";; *) CLASS="$CLASS $f";; esac; done
CLASS="$CLASS $N/lib/unneeded.cap $S_/regrown.cap $S_/acting.cap $S_/supple.cap $S_/carried.cap research/keel-athletes/lib/footwork.cap"
CLASS="$CLASS $N/lib/clinging.cap $N/lib/turnout.cap $N/lib/performer.cap $N/lib/slipper.cap $N/lib/kept.cap $N/lib/joiner.cap $N/lib/studio.cap $N/lib/grand.cap $N/lib/shots.cap $N/lib/barre.cap $N/lib/teacher.cap $N/lib/pianist.cap"
