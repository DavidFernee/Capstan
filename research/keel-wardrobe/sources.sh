# Which files make up each program. Sourced by check.sh, from the top of the repository. The people a garment is cut round, and the cutting, come from research/keel-athletes and research/keel-modern, unchanged.
M=research/keel-modern; mkdir -p "$M/build"; . "$M/sources.sh"; D=research/keel-wardrobe; mkdir -p "$D/build"
# What a cloth is made of comes from research/keel-cloth. Its finery, which would clash with the people's own names, is left out but for one type.
sed -n '/^export struct Finish {/,/^}/p' research/keel-cloth/lib/finery.cap > "$D/build/finish.cap"
grep -q 'Fabric? other' "$D/build/finish.cap" || { echo "FAIL: Finish has moved; sources.sh must be mended"; exit 1; }
CLOTH="$D/build/finish.cap research/keel-cloth/lib/fabric.cap"
KINDS="$D/lib/loose.cap $D/lib/garment.cap $D/lib/shirts.cap $D/lib/trousers.cap $D/lib/skirts.cap $D/lib/jackets.cap $D/lib/socks.cap $D/lib/gloves.cap"
# What dresses a crowd is left out, and in GARMENTS the camera, so that the native compiler, which takes a program of a certain size and no more, takes these.
CUTTING=""; for f in $MODERN; do case $f in */outfit.cap|*/drops.cap|*/carried.cap) ;; *) CUTTING="$CUTTING $f";; esac; done
GARMENTS="$(blind $CUTTING $CLOTH $KINDS)"             # to cut one, with no picture made of it
PICTURED="$CUTTING $CLOTH $KINDS"                      # to cut one and photograph it
HEADWEAR="$GARMENTS $D/lib/headwear.cap"               # to cut a hat, which needs a head
UNDERWEAR="$GARMENTS $D/lib/underwear.cap"             # to cut underwear or swimwear
LOOSE="$D/lib/loose.cap"                                                                                  # to read one: this file and no other
