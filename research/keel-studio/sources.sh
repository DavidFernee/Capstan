# Which files make up each program. Sourced by check.sh and draft.sh; $N is this folder.
# The people are keel-athletes', but for what they never use here; what any dancer needs besides is keel-swan's; the camera is this folder's lib/daylight, which has the same names as theirs.
STUDIO_=$N; N=research/keel-athletes; . "$N/sources.sh"; N=$STUDIO_; S_=research/keel-swan/lib
CLASS=""; for f in $(calm $(without "sports scenes viewing outline likeness gear plays tape girths touch oval cloth_moving feeling crowd gait holding ready moments three swim_cap suit")); do case "$f" in */lib/camera.cap) CLASS="$CLASS $N/lib/daylight.cap $S_/stagecloth.cap $N/lib/studiocloth.cap";; *) CLASS="$CLASS $f";; esac; done
CLASS="$CLASS $N/lib/unneeded.cap research/keel-athletes/lib/no_swimmers.cap $S_/regrown.cap $S_/acting.cap $S_/supple.cap $S_/carried.cap"
CLASS="$CLASS $N/lib/clinging.cap $N/lib/turnout.cap $N/lib/performer.cap $N/lib/slipper.cap $N/lib/sole.cap $N/lib/kept.cap $N/lib/joiner.cap $N/lib/studio.cap $N/lib/grand.cap $N/lib/shots.cap $N/lib/barre.cap $N/lib/pianist.cap"
# Only the teacher walks, and with her feet and the rest it would be over the limit: her program has them (LESSON) and goes without the pianist, the piano all haircuts but her own and the veins under her sleeves, and the others go without her.
ALL_=$CLASS; CLASS=""; LESSON=""
for f in $ALL_; do case "$f" in */moves.cap|*/pace.cap|*/swung.cap) LESSON="$LESSON $f";; */pianist.cap|*/grand.cap) CLASS="$CLASS $f";; */veins.cap) CLASS="$CLASS $f"; LESSON="$LESSON research/keel-athletes/lib/plain_arms.cap";; */keel-hair/lib/catalogue.cap) CLASS="$CLASS $f"; LESSON="$LESSON $N/lib/one_bun.cap";; *) CLASS="$CLASS $f"; LESSON="$LESSON $f";; esac; done
LESSON="$LESSON research/keel-athletes/lib/footwork.cap $N/lib/calls.cap $N/lib/teacher.cap"
