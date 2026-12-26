# Which files make up each program. Sourced by check.sh and pictures.sh; $N is this folder.
PHYS=research/keel-physics; ENGINE="research/keel-twin/lib/science/real.cap $PHYS/lib/number.cap $PHYS/lib/solid.cap $PHYS/lib/body.cap $PHYS/lib/contact.cap $PHYS/lib/solve.cap $PHYS/lib/joint.cap $PHYS/lib/world.cap"
LIGHT="$N/lib/sizes.cap $N/lib/drive.cap $N/lib/pace.cap"                          # gears and speed: after real.cap, no engine
CYCLE="$ENGINE $LIGHT $N/lib/upright.cap $N/lib/paper.cap $N/lib/cyclist.cap"
# What a picture takes: the athletes' camera and bodies, then the bicycle. The engine is left out, since with it a program is past the compiler's limit
# on size: a ride is worked out first, written down (programs/ride.cap) and then drawn.
# The native compiler counts its own runtime towards that limit, so what no picture here uses is left out too: other sports, matches, and sheets of several pictures.
UNUSED=""; for f in matches outline easel tape sports touch gait likeness scenes oval; do UNUSED="$UNUSED research/keel-athletes/lib/$f.cap"; done
UNUSED="$UNUSED research/keel-athletes/holding/holding.cap research/keel-athletes/holding/three.cap research/keel-visage/lib/crowd.cap research/keel-visage/lib/feeling.cap"
picture_sources() { local mine=$N; N=research/keel-athletes; . $N/sources.sh; N=$mine; DRAWN=""; for f in $PHOTO $LIGHT $N/lib/parts.cap $N/lib/chain.cap $N/lib/saddled.cap; do case " $DRAWN $UNUSED " in *" $f "*) ;; *) DRAWN="$DRAWN $f";; esac; done; }
WRITTEN="research/keel-athletes/lib/carry.cap research/keel-athletes/crowd/lib/bundle.cap $N/lib/written.cap"                # after $DRAWN: a rider and a bicycle written out for another program
ABLE="research/keel-athletes/training/frame.cap research/keel-athletes/training/able.cap $N/lib/ability.cap"                  # after $DRAWN: what a body and its training can do on a bicycle
