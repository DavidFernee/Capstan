# Which files make up each program. Sourced by check.sh; $N is this folder.
REAL=research/keel-twin/lib/science/real.cap
SQUEAK="$REAL $N/lib/rubber.cap $N/lib/squeak.cap $N/lib/treads.cap"                                                             # the sound by itself: nothing that draws
HALL="$N/lib/hall.cap"                                                                                              # after $SQUEAK
MINE_=$N; N=research/keel-athletes; . "$N/sources.sh"; N=$MINE_
COURT="$N/lib/steps.cap"                                                                # after $SQUEAK: footfalls
SHAPES="$N/lib/nobody.cap"; for f in $BODY; do case "$f" in */keel-hands/*|*/thews.cap|*/neck.cap|*/fat.cap|*/swell.cap|*/lungs.cap|*/breath.cap|*/flesh.cap|*/palms.cap|*/touch.cap|*/head.cap|*/ear.cap|*/settle.cap|*/visage.cap|*/feeling.cap|*/folk.cap|*/measured.cap|*/crowd.cap|*/swaying.cap) ;; *) SHAPES="$SHAPES $f";; esac; done
SHOES="$N/lib/rubber.cap $N/lib/treads.cap $N/lib/sneaker.cap $N/lib/range.cap"                                  # after keel-athletes' $PHOTO, or with $STUDIO
STUDIO="$SHAPES research/keel-athletes/lib/camera.cap $N/lib/shelf.cap $SHOES"                 # shoes on a court, with nobody in them
WORN="$(N=research/keel-athletes; without "likeness outline tape touch borne feeling oval gait crowd holding three sports scenes anyone girths viewing") $SHOES $N/lib/on_feet.cap"                 # shoes on a shared person
