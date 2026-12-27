# Which files make up each program. Sourced by check.sh, from the top of the repository. The people a garment is cut round, and the cutting, come from research/keel-athletes and research/keel-modern, unchanged.
M=research/keel-modern; mkdir -p "$M/build"; . "$M/sources.sh"; D=research/keel-wardrobe; mkdir -p "$D/build"
# CLOTH, what a cloth is made of, and RACK, the plain garments that outfits are lists of, are named there too.
KINDS="$RACK $D/lib/socks.cap $D/lib/gloves.cap"
# What dresses a crowd is left out, and in GARMENTS the camera, so that the native compiler, which takes a program of a certain size and no more, takes these.
CUTTING=""; for f in $MODERN; do case " $RACK " in *" $f "*) continue;; esac; case $f in */outfit.cap|*/dressing.cap|*/drops.cap|*/carried.cap|*/tailored.cap|*/suits.cap|*/hose.cap|*/stands_in.cap) ;; */no_swimmers.cap) CUTTING="$CUTTING $N/lib/swim_cap.cap $N/lib/suit.cap";; *) CUTTING="$CUTTING $f";; esac; done
GARMENTS="$(bald $(blind $CUTTING $KINDS))"             # to cut one, with no picture made of it
PICTURED="$CUTTING $KINDS"                      # to cut one and photograph it
HEADWEAR="$GARMENTS $D/lib/headwear.cap"               # to cut a hat, which needs a head
UNDERWEAR="$GARMENTS $D/lib/underwear.cap"             # to cut underwear or swimwear
STRETCH="$(bald $CUTTING $KINDS) $D/lib/underwear.cap $D/lib/strap_load.cap $D/lib/strap_fittings.cap $D/lib/stretch.cap $D/lib/road_wear.cap $D/lib/road_shoe.cap $M/lib/positions.cap $M/lib/fewer.cap"      # to cut stretch clothes and photograph them
DANCED=""; for f in $PICTURED $D/lib/underwear.cap $D/lib/strap_load.cap $D/lib/strap_fittings.cap $D/lib/stretch.cap $D/lib/hose.cap $D/lib/road_wear.cap $D/lib/road_shoe.cap $D/lib/over_dancewear.cap $M/lib/fewer.cap; do case $f in */socks.cap|*/gloves.cap|*/jackets.cap|*/sports.cap|*/trousers.cap|*/wardrobe.cap|*/scenes.cap|*/hats.cap) ;; *) DANCED="$DANCED $f";; esac; done      # and to put them on people
LOOSE="lib/std/text.cap $N/lib/figures.cap $D/lib/loose.cap $D/lib/loose_read.cap"; SENT="$N/lib/sender.cap $D/lib/loose_sent.cap"                                                                                  # to read one, and nothing else of Keel; and what to add to write one
