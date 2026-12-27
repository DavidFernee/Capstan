# Which files make up each program. Sourced by check.sh; $N is research/keel-athletes, whose sources.sh comes first.
G_=$N/gymnastics
FLYING="$G_/lib/parts.cap $G_/lib/shapes.cap $G_/lib/pushing.cap $G_/lib/aloft.cap"        # a body by its angles, thrown and landed: after $MOVING or anything larger
HALL="$G_/lib/hall.cap"
WHO="$BYSPORT $G_/lib/gymnast.cap"          # after $TRAINING
DOING="$G_/lib/routine.cap $G_/lib/tumbling.cap $G_/lib/vaulting.cap $G_/lib/skills.cap $G_/lib/learnt.cap $G_/lib/hurdle.cap $G_/lib/rounding.cap $G_/lib/training.cap $G_/lib/limber.cap"      # the skills and drills, as learnt
ROUTINES="$DOING $G_/lib/cartwheel.cap $G_/lib/boarding.cap $G_/lib/basics.cap $G_/lib/judging.cap $G_/lib/practice.cap"      # after $WHO and $HALL
DRAWING="$(without "outline girths likeness crowd feeling tape touch scenes oval viewing anyone gait holding three sports plays borne") $G_/lib/no_turf.cap $N/lib/viewing.cap $N/lib/anyone.cap $N/training/frame.cap $N/training/able.cap $FLYING $HALL $WHO $ROUTINES $G_/lib/drawn.cap"      # gymnasts of the shared bodies, dressed. More than the compiler takes until ../whittle.py has left out what the program never uses, as check.sh does
