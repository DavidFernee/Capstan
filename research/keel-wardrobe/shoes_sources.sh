# Which files make up each shoe program. Sourced by check_shoes.sh, from the top of the repository. The last, the cutting and the painter come from research/keel-sneakers, unchanged.
K=research/keel-sneakers; N=$K; . "$K/sources.sh"; D=research/keel-wardrobe
LOOSE_SHOE="$D/lib/loose_shoe.cap"                       # to read one: this file and no other
SHOE_STUDIO="$STUDIO $LOOSE_SHOE $D/lib/shoes.cap"       # to make and photograph one, with nobody in it
# On a shared person. The fourteen sneakers (range.cap) are left out: with them it is more than the compiler takes.
SHOES_ON="$(for f in $WORN; do case "$f" in */keel-sneakers/lib/range.cap) ;; *) printf '%s ' "$f";; esac; done) $LOOSE_SHOE $D/lib/shoes.cap $D/lib/shoes_on.cap"
