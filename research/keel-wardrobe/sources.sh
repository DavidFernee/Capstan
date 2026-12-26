# Which files make up each program. Sourced by check.sh, from the top of the repository. The people a garment is cut round, and the cutting, come from research/keel-athletes and research/keel-modern, unchanged.
M=research/keel-modern; mkdir -p "$M/build"; . "$M/sources.sh"; D=research/keel-wardrobe; mkdir -p "$D/build"
# CLOTH, what a cloth is made of, and RACK, the plain garments that outfits are lists of, are named there too.
KINDS="$RACK $D/lib/socks.cap $D/lib/gloves.cap"
# What dresses a crowd is left out, and in GARMENTS the camera, so that the native compiler, which takes a program of a certain size and no more, takes these.
CUTTING=""; for f in $MODERN; do case " $CLOTH $RACK " in *" $f "*) continue;; esac; case $f in */outfit.cap|*/dressing.cap|*/drops.cap|*/carried.cap) ;; *) CUTTING="$CUTTING $f";; esac; done
GARMENTS="$(blind $CUTTING $CLOTH $KINDS)"             # to cut one, with no picture made of it
PICTURED="$CUTTING $CLOTH $KINDS"                      # to cut one and photograph it
HEADWEAR="$GARMENTS $D/lib/headwear.cap"               # to cut a hat, which needs a head
UNDERWEAR="$GARMENTS $D/lib/underwear.cap"             # to cut underwear or swimwear
LOOSE="$D/lib/loose.cap"                                                                                  # to read one: this file and no other
