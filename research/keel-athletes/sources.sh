# Which files make up each program. Sourced by check.sh and draft.sh; $N is this folder.
HERE_=$N; N=research/keel-furniture; . "$N/sources.sh"; N=$HERE_; . research/keel-visage/sources.sh                 # the light tracer's polish, the tree, shapes and timber come from Keel's furniture
BODY="$PICTURES $N/lib/build.cap $N/lib/rig.cap $N/lib/thews.cap $N/lib/neck.cap $N/lib/clay.cap $N/lib/flesh.cap $N/lib/touch.cap $VISAGE $N/lib/head.cap"
MADE_="$BODY $N/lib/camera.cap $N/lib/paints.cap $N/lib/hide.cap $N/lib/belly.cap $N/lib/tail.cap $N/lib/tresses.cap $N/lib/person_parts.cap $N/lib/felt.cap $N/lib/tailor.cap $N/lib/shod.cap $N/lib/oval.cap $N/lib/moves.cap $N/lib/gear.cap $N/lib/person.cap $N/lib/plays.cap $N/lib/tape.cap $N/lib/easel.cap $N/lib/outline.cap $N/holding/holding.cap $N/holding/three.cap $N/lib/sports.cap $N/lib/scenes.cap $N/lib/matches.cap"
PHOTO="$MADE_ $N/lib/borne.cap $N/lib/anyone.cap"
TRAINING="$N/training/frame.cap $N/training/able.cap $N/training/doing.cap $N/training/roles.cap"                                # what training does to somebody, and what they can then do: after $PHOTO
# Keel football's match: its sides, and players written out for a stadium. Without people carried by their bones, which with all this are more than the compiler takes.
MATCH_="$MADE_ $TRAINING $N/lib/carry.cap $N/football/moves/form.cap $N/football/moves/play.cap $N/football/moves/kicks.cap $N/football/moves/against.cap $N/football/moves/signals.cap $N/football/moves/taken.cap $N/football/moves/footy.cap $N/football/match/theirs.cap $N/football/match/squad.cap"
