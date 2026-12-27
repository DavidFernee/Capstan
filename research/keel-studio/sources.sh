# Which files make up each program. Sourced by check.sh and draft.sh; $N is this folder.
# The people are keel-athletes', but for what they never use here; what any dancer needs besides is keel-swan's; the camera is this folder's lib/daylight, which has the same names as theirs.
STUDIO_=$N; N=research/keel-athletes; . "$N/sources.sh"; N=$STUDIO_; S_=research/keel-swan/lib
CLASS=""; for f in $(calm $(without "sports scenes viewing outline likeness gear plays tape girths touch oval cloth_moving feeling crowd gait holding ready moments three swim_cap suit")); do case "$f" in */lib/camera.cap) CLASS="$CLASS $N/lib/daylight.cap research/keel-wardrobe/lib/dancewear.cap $S_/stagecloth.cap $N/lib/studiocloth.cap";; *) CLASS="$CLASS $f";; esac; done
CLASS="$CLASS $N/lib/unneeded.cap research/keel-athletes/lib/no_swimmers.cap $S_/whole.cap $S_/regrown.cap $S_/acting.cap $S_/supple.cap $S_/welded.cap $S_/carried.cap"
# What they wear is cut and sewn by keel-wardrobe (lib/garments).
W_=research/keel-wardrobe/lib; M_=research/keel-modern; mkdir -p "$N/build"; sed -n '/^export struct Finish {/,/^}/p' research/keel-cloth/lib/finery.cap > "$N/build/finish.cap"
CLASS="$CLASS $M_/lib/cloth_numbers.cap $M_/lib/shirt_cut.cap $W_/cuts.cap $N/build/finish.cap research/keel-cloth/lib/fabric.cap $W_/garment.cap $W_/shirts.cap $W_/trousers.cap $W_/skirts.cap $W_/loose.cap $W_/underwear.cap $M_/lib/fewer.cap $W_/strap_load.cap $W_/strap_fittings.cap $W_/stretch.cap $W_/stretch_look.cap $W_/over_dancewear.cap $W_/ballet_slipper.cap $N/lib/garments.cap"
CLASS="$CLASS $N/lib/clinging.cap $N/lib/turnout.cap $N/lib/performer.cap $N/lib/sole.cap $N/lib/kept.cap $N/lib/joiner.cap $N/lib/studio.cap $N/lib/grand.cap $N/lib/shots.cap $N/lib/barre.cap $N/lib/pianist.cap"
# Only the teacher walks, and with her feet and the rest it would be over the limit: her program has them (LESSON) and goes without the pianist, the piano all haircuts but her own and the veins under her sleeves, and the others go without her.
ALL_=$CLASS; CLASS=""; LESSON=""
for f in $ALL_; do case "$f" in */moves.cap|*/swung.cap) LESSON="$LESSON $f";; */pianist.cap|*/grand.cap) CLASS="$CLASS $f";; */veins.cap) CLASS="$CLASS $f"; LESSON="$LESSON research/keel-athletes/lib/plain_arms.cap";; */keel-hair/lib/catalogue.cap) CLASS="$CLASS $f"; LESSON="$LESSON $N/lib/one_bun.cap";; *) CLASS="$CLASS $f"; LESSON="$LESSON $f";; esac; done
LESSON="$LESSON research/keel-athletes/lib/gait.cap research/keel-athletes/lib/footwork.cap $N/lib/calls.cap $N/lib/teacher.cap"
