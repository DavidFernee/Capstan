# Which files make up each program. Sourced by check.sh; $M is this folder. Everybody and everything but the clothes comes from research/keel-athletes, unchanged.
M=research/keel-modern; mkdir -p "$M/build"; N=research/keel-athletes; . "$N/sources.sh"; N=research/keel-athletes
# Its colours, with one line added to `kit_look` as it is read: a cloth numbered 40 to 99 is asked for in lib/cottons. A copy made each time, so that what changes there changes here.
sed 's/^export void kit_look([^)]*){/&if(c.cloth>=40\&\&c.cloth<100){modern_look(p,k,c,s,gx,gy,gz,foot,near);return;}/' "$N/lib/paints.cap" > "$M/build/paints.$$" && mv "$M/build/paints.$$" "$M/build/paints.cap"
grep -q modern_look "$M/build/paints.cap" || { echo "FAIL: kit_look has changed; sources.sh must be mended"; exit 1; }
# One line of its viewing room, which gives a number to a piece of clothing; the room itself is left out.
grep '^export int kit_(' "$N/lib/viewing.cap" > "$M/build/kits.cap" || { echo "FAIL: kit_ has moved; sources.sh must be mended"; exit 1; }
# The compiler takes a program of a certain size and no more, so what these programs do not use is left out: sport, films and likenesses.
ours() { kept_=""; for f in $(unarmed $(bare $(${2:-without} "$1"))); do if [ "$f" = "$N/lib/paints.cap" ]; then f=$M/build/paints.cap; fi; kept_="$kept_ $f"; done; echo "$kept_"; }
WARDROBE="research/keel-wardrobe/lib/hats.cap research/keel-hair/onto/under_hat.cap research/keel-wardrobe/lib/hat_hair.cap research/keel-wardrobe/lib/carried.cap"
# The plain garments an outfit is a list of. What a cloth is made of comes from research/keel-cloth; its finery, which would clash with the people's own names, is left out but for one type.
W=research/keel-wardrobe
sed -n '/^export struct Finish {/,/^}/p' research/keel-cloth/lib/finery.cap > "$M/build/finish.cap"
grep -q 'Fabric? other' "$M/build/finish.cap" || { echo "FAIL: Finish has moved; sources.sh must be mended"; exit 1; }
CLOTH="$M/build/finish.cap research/keel-cloth/lib/fabric.cap"
NAMED="$M/lib/cloth_numbers.cap $M/lib/shirt_cut.cap $W/lib/cuts.cap $CLOTH $W/lib/garment.cap $W/lib/shirts.cap $W/lib/trousers.cap $W/lib/skirts.cap $W/lib/jackets.cap $W/lib/sports.cap"      # only to name garments, which is little: to wear on an athlete, with $W/lib/kit.cap, after any of research/keel-athletes' lists that has the tailor
RACK="$NAMED $W/lib/loose.cap $W/lib/by_itself.cap"      # and to have one by itself, for physics, which no outfit needs
CLOTHES="$M/build/kits.cap $M/lib/hanging.cap $M/lib/shirt.cap $W/lib/stretch_look.cap $W/lib/leather_look.cap $M/lib/cottons.cap $M/lib/drops.cap $M/lib/fabrics.cap $M/lib/wardrobe.cap $WARDROBE $NAMED $W/lib/tailored.cap $W/lib/suits.cap $W/lib/hose.cap $M/lib/outfit.cap $M/lib/dressing.cap"
MODERN="$(ours "balls viewing likeness outline tape girths touch feeling crowd sports gait borne oval three scenes plays suit swim_cap") $N/lib/no_swimmers.cap $CLOTHES $M/lib/positions.cap $M/lib/stands_in.cap"      # with the people themselves, and nobody dressed to swim
CHOSEN="$N/lib/plain_arms.cap $N/lib/no_relief.cap"; for f in $MODERN; do case $f in */lib/veins.cap|*/lib/relief.cap) ;; *) CHOSEN="$CHOSEN $f";; esac; done      # and with whole outfits chosen as well, which is too much for the compiler unless their arms go without veins and no muscle stands out as it works
# What mounted men wore about 1903 to 1918, for anybody: after $MODERN.
MOUNTED="$W/lib/straps.cap $W/lib/tunics.cap $W/lib/breeches.cap $W/lib/leather_leggings.cap $W/lib/bandolier.cap $W/lib/plume.cap $W/lib/light_horse.cap"
HANDED="$(ours "balls viewing likeness outline tape girths touch feeling crowd sports gait three scenes plays" hairless) research/keel-cloth/lib/weather.cap $(bald $CLOTHES)"                             # and with the 66 bones that carry them, and nobody's hair, since no picture is made
ALL_="$HANDED $M/lib/fewer.cap $N/lib/ease.cap $N/lib/dealt.cap $N/lib/sender.cap $M/lib/packed.cap"; PACKED=""; HANDED=""; for f in $ALL_; do case $f in */drops.cap|*/anyone.cap|*/at_ease.cap) ;; *) HANDED="$HANDED $f";; esac; done; HANDED=$(blind $HANDED)
for f in $ALL_; do case $f in */drops.cap|*/fewer.cap|*/anyone.cap|*/at_ease.cap) ;; *) PACKED="$PACKED $f";; esac; done; PACKED=$(blind $PACKED)      # outfits written down, for a crowd
SEATED="$(without "viewing likeness outline tape girths touch feeling crowd sports gait three scenes plays") $M/build/kits.cap $N/lib/dealt.cap $N/lib/hometown.cap $N/crowd/lib/fan.cap lib/std/text.cap $N/lib/figures.cap $M/lib/unpacked.cap"      # and read again, on the crowd's own builds, with none of this library but the reader
