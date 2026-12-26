# Which files make up each program. Sourced by check.sh; $N is research/keel-athletes, whose sources.sh comes first.
G_=$N/gymnastics
FLYING="$G_/lib/parts.cap $G_/lib/shapes.cap $G_/lib/pushing.cap $G_/lib/aloft.cap"        # a body by its angles, thrown and landed: after $MOVING or anything larger
HALL="$G_/lib/hall.cap"
WHO="$G_/lib/gymnast.cap"          # after $TRAINING
ROUTINES="$G_/lib/routine.cap $G_/lib/tumbling.cap $G_/lib/vaulting.cap $G_/lib/practice.cap $G_/lib/learnt.cap $G_/lib/training.cap"      # after $WHO and $HALL
DRAWING="$(without "outline girths likeness crowd feeling tape touch scenes oval viewing anyone gait holding three sports plays") $G_/lib/no_turf.cap $N/lib/viewing.cap $N/lib/anyone.cap $N/training/frame.cap $N/training/able.cap $FLYING $HALL $WHO $ROUTINES $G_/lib/drawn.cap"      # gymnasts of the shared bodies, dressed
