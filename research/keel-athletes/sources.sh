# Which files make up each program. Sourced by check.sh and draft.sh; $N is this folder.
HERE_=$N; N=research/keel-furniture; . "$N/sources.sh"; N=$HERE_; . research/keel-visage/sources.sh                 # the light tracer's polish, the tree, shapes and timber come from Keel's furniture
# Of the furniture, only what a picture of people needs: whole rooms, stations and pianos took a program with hair in it past the compiler's limit on size.
NEEDED=""; for f in $PICTURES; do case "$f" in */seats.cap|*/tables.cap|*/storage.cap|*/plans.cap|*/levant.cap|*/stations.cap|*/camp.cap|*/horselines.cap|*/railway.cap|*/wells.cap|*/dressing.cap|*/workshops.cap|*/workrooms.cap|*/piano.cap|*/wanted.cap|*/settings.cap|*/suites.cap) ;; *) NEEDED="$NEEDED $f";; esac; done
HANDS=""; for f in bones sinews living will skin worn; do HANDS="$HANDS research/keel-hands/lib/$f.cap"; done      # the hand every body wears
BODY="$NEEDED $HANDS $N/lib/build.cap $N/lib/rig.cap $N/lib/thews.cap $N/lib/neck.cap $N/lib/clay.cap $N/lib/flesh.cap $N/lib/palms.cap $N/lib/touch.cap $VISAGE $N/lib/head.cap"
W=research/keel-hair; HAIR="research/keel-cloth/lib/weather.cap $W/lib/fibre.cap $W/lib/curl.cap $W/lib/weathered.cap $W/lib/rod.cap $W/lib/solid.cap $W/lib/skull.cap $W/onto/any_head.cap $W/lib/style.cap $W/lib/beard.cap $W/lib/groom.cap $W/lib/catalogue.cap $W/onto/athlete.cap $W/onto/picker.cap"      # what its own sources.sh calls ONTO
PHOTO="$BODY $N/lib/camera.cap $N/lib/paints.cap $N/lib/hide.cap $N/lib/belly.cap $N/lib/tail.cap $N/lib/tresses.cap $HAIR $N/lib/barber.cap $N/lib/person_parts.cap $N/lib/felt.cap $N/lib/tailor.cap $N/lib/shod.cap $N/lib/oval.cap $N/lib/moves.cap $N/lib/gait.cap $N/lib/gear.cap $N/lib/person.cap $N/lib/borne.cap $N/lib/plays.cap $N/lib/tape.cap $N/lib/outline.cap $N/holding/holding.cap $N/holding/three.cap $N/lib/sports.cap $N/lib/scenes.cap $N/lib/anyone.cap $N/lib/likeness.cap"
# The compiler takes a program of a certain size and no more, and everything above is close to it. So a program with more of its own leaves out what it does not use:
#   $(without "likeness feeling")        $PHOTO, but for those files
without() { kept_=""; for f in $PHOTO; do case " $1 " in *" $(basename "$f" .cap) "*) ;; *) kept_="$kept_ $f";; esac; done; echo "$kept_"; }
PULLS="$N/lib/pulls.cap"                                                # which muscles work when: after $PHOTO
EASEL="$N/lib/easel.cap"                                                # a body in plain clay: after $PHOTO
SHUFFLE="$N/lib/shuffle.cap"         # going sideways: after any of these. Kept apart because some programs are near the most the compiler takes
MATCHES="$(without "likeness feeling tape outline anyone touch borne") $N/lib/matches.cap"         # two people and a ball, mid-game: in place of $PHOTO
TRAINED="$(without "outline scenes anyone likeness crowd feeling tape oval touch borne") $N/training/frame.cap $N/training/able.cap $N/training/doing.cap $N/training/breathing.cap $N/training/roles.cap"      # what training does to somebody, and what they can then do: in place of $PHOTO
