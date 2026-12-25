# Which files make up each program. Sourced by check.sh and draft.sh; $N is this folder.
HERE_=$N; N=research/keel-furniture; . "$N/sources.sh"; N=$HERE_                 # the light tracer's polish, the tree, shapes and timber come from Keel's furniture
BODY="$PICTURES $N/lib/build.cap $N/lib/rig.cap $N/lib/thews.cap $N/lib/neck.cap $N/lib/putty.cap $N/lib/clay.cap $N/lib/flesh.cap $N/lib/ear.cap $N/lib/visage.cap $N/lib/head.cap"
PHOTO="$BODY $N/lib/camera.cap $N/lib/paints.cap $N/lib/tail.cap $N/lib/tresses.cap $N/lib/person_parts.cap $N/lib/felt.cap $N/lib/tailor.cap $N/lib/shod.cap $N/lib/oval.cap $N/lib/moves.cap $N/lib/gear.cap $N/lib/person.cap $N/lib/plays.cap $N/lib/tape.cap $N/lib/easel.cap $N/lib/outline.cap $N/lib/sports.cap $N/lib/scenes.cap $N/lib/matches.cap"
