# Which files make up each program. Sourced by check.sh; $N is research/keel-athletes, whose sources.sh comes first.
A_=$N/athletics
SPRINT="research/keel-physics/lib/sand.cap $A_/lib/pit.cap $A_/lib/sprint.cap"                                   # a flat-out run from the blocks: after $SKILLED, or anything with $TRAINING
SPRINTING="$A_/lib/sprinting.cap $A_/lib/over.cap"                             # the whole body through it: after $SPRINT
LEAP="$A_/lib/leap.cap $A_/lib/sandy.cap"                                       # the long jump: after $SPRINTING
HURDLE="$A_/lib/hurdle.cap $A_/lib/walkover.cap"                                   # hurdle races: after $LEAP
FLOP="$A_/lib/flop.cap $A_/lib/curve.cap"                      # the high jump: after $LEAP and the gymnasts' $FLYING (gymnastics/sources.sh)
PUT="$A_/lib/put.cap"                                         # the shot put: after $SPRINTING
RACING="$(bare $(without "outline likeness crowd feeling tape girths touch scenes oval viewing anyone three sports plays borne gait")) $N/gymnastics/lib/no_turf.cap $N/lib/viewing.cap $N/lib/anyone.cap $N/training/frame.cap $N/training/able.cap $SPRINT $SPRINTING $A_/lib/lane.cap"      # sprinters of the shared bodies, dressed: in place of $PHOTO
DISCUS="$A_/lib/disc.cap $A_/lib/discus.cap"                      # the discus: after $PUT and the gymnasts' $FLYING
