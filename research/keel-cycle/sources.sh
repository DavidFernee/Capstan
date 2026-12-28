# Which files make up each program. Sourced by check.sh and pictures.sh; $N is this folder.
PHYS=research/keel-physics; ENGINE="research/keel-twin/lib/science/real.cap $PHYS/lib/number.cap $PHYS/lib/solid.cap $PHYS/lib/body.cap $PHYS/lib/contact.cap $PHYS/lib/solve.cap $PHYS/lib/joint.cap $PHYS/lib/world.cap"
LIGHT="$N/lib/sizes.cap $N/lib/drive.cap $N/lib/pace.cap"                          # gears and speed: after real.cap, no engine
LINE="research/keel-twin/lib/science/real.cap $PHYS/lib/number.cap $LIGHT $N/lib/line.cap"                                      # riders behind one another, no engine
CYCLE="$ENGINE $LIGHT $N/lib/upright.cap $N/lib/paper.cap $N/lib/cyclist.cap"
# What a picture takes: the athletes' camera and bodies, then the bicycle. The engine is left out, since with it a program is past the compiler's limit
# on size: a ride is worked out first, written down (programs/ride.cap) and then drawn.
# The native compiler counts its own runtime towards that limit, so what no picture here uses is left out too: other sports, matches, and sheets of several pictures.
UNUSED=""; for f in matches outline easel tape sports touch gait likeness scenes plays moves gear moments posing girths swung; do UNUSED="$UNUSED research/keel-athletes/lib/$f.cap"; done
UNUSED="$UNUSED research/keel-athletes/holding/holding.cap research/keel-athletes/holding/ready.cap research/keel-athletes/holding/three.cap research/keel-visage/lib/crowd.cap research/keel-visage/lib/feeling.cap"
picture_sources() {
    local f mine=$N D M W K_ _w; . research/keel-wardrobe/sources.sh; N=$mine; DRAWN=""
    # The athletes' people, with hair that keeps still, since a rider's is under a helmet, and without the rules for loose cloth that swings, since a rider wears none, and without the veins of the arms; then keel-wardrobe's stretch clothes, and the paints that know their cloth.
    for f in $(N=research/keel-athletes; calm $(bare $(without "cloth_moving creases"))) $DANCED research/keel-wardrobe/lib/close_dress.cap $BYSPORT research/keel-athletes/lib/no_swimmers.cap $N/lib/no_cottons.cap $N/lib/no_sport.cap $LIGHT $N/lib/parts.cap $N/lib/chain.cap $N/lib/posture.cap $N/lib/saddled.cap; do
        case $f in research/keel-athletes/lib/paints.cap) f=research/keel-modern/build/paints.cap;; */strap_fittings.cap) f=$N/lib/no_straps.cap;; */keel-athletes/lib/veins.cap) f=research/keel-athletes/lib/plain_arms.cap;; */keel-hair/onto/swings.cap|*/keel-hair/lib/moving.cap|*/keel-athletes/lib/oval.cap|*/keel-athletes/lib/suit.cap|*/keel-athletes/lib/swim_cap.cap|*/strap_load.cap|*/keel-modern/lib/cottons.cap|*/keel-modern/lib/fabrics.cap|*/no_gear.cap|*/keel-athletes/lib/balls.cap|*/kits.cap|$N/lib/pace.cap) continue;; esac
        case " $DRAWN $UNUSED " in *" $f "*) ;; *) DRAWN="$DRAWN $f";; esac
    done; }
WRITTEN="research/keel-athletes/lib/sender.cap research/keel-athletes/lib/carry.cap research/keel-athletes/lib/ease.cap research/keel-athletes/crowd/lib/bundle.cap $N/lib/written.cap"                # after $DRAWN: a rider and a bicycle written out for another program
ABLE="$N/lib/pace.cap research/keel-athletes/training/frame.cap research/keel-athletes/training/able.cap $N/lib/ability.cap"                  # after $DRAWN: what a body and its training can do on a bicycle
# For a program that measures riders or writes them down and draws no picture: call after picture_sources. Those are close to the limit, so a stand-in takes the place of what draws.
undrawn_sources() { local f all=$DRAWN; DRAWN="$N/lib/no_picture.cap"; for f in $all; do case $f in lib/shroud/*) ;; *) DRAWN="$DRAWN $f";; esac; done; }
writer_sources() { local f all; undrawn_sources; all=$DRAWN; DRAWN=""; for f in $all; do case $f in */lib/polish.cap) ;; */keel-athletes/lib/camera.cap) DRAWN="$DRAWN research/keel-athletes/lib/shutter.cap";; *) DRAWN="$DRAWN $f";; esac; done; }
PRACTICE="$N/lib/drills.cap"                                                                                                   # after $DRAWN: what a rider does in training
# The same with bones and no body, for a program that watches the training and draws nobody.
bones_sources() { local mine=$N; N=research/keel-athletes; . $N/sources.sh; N=$mine; BONES="$MOVING research/keel-athletes/lib/possible.cap $LIGHT $N/lib/no_shapes.cap $N/lib/parts.cap $N/lib/chain.cap $N/lib/posture.cap $PRACTICE"; }
