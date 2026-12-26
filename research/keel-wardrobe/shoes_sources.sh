# Which files make up each shoe program. Sourced by check_shoes.sh, from the top of the repository. The last, the cutting and the painter come from research/keel-sneakers, unchanged.
K=research/keel-sneakers; N=$K; . "$K/sources.sh"; D=research/keel-wardrobe
LOOSE_SHOE="$D/lib/loose_shoe.cap"                       # to read one: this file and no other
SHOE_STUDIO="$STUDIO $LOOSE_SHOE $D/lib/shoes.cap"       # to make and photograph one, with nobody in it
