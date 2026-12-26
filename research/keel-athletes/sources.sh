# Which files make up each program. Sourced by check.sh and draft.sh; $N is this folder.
HERE_=$N; N=research/keel-furniture; . "$N/sources.sh"; N=$HERE_; . research/keel-visage/sources.sh                 # the light tracer's polish, the tree, shapes and timber come from Keel's furniture
# Of the furniture, only what a picture of people needs: whole rooms, stations and pianos took a program with hair in it past the compiler's limit on size.
NEEDED=""; for f in $PICTURES; do case "$f" in */seats.cap|*/tables.cap|*/storage.cap|*/plans.cap|*/levant.cap|*/stations.cap|*/camp.cap|*/horselines.cap|*/railway.cap|*/wells.cap|*/dressing.cap|*/workshops.cap|*/workrooms.cap|*/piano.cap|*/wanted.cap|*/settings.cap|*/suites.cap) ;; *) NEEDED="$NEEDED $f";; esac; done
HANDS=""; for f in bones sinews living will skin worn; do HANDS="$HANDS research/keel-hands/lib/$f.cap"; done      # the hand every body wears
BODY="$NEEDED $HANDS $N/lib/build.cap $N/lib/rig.cap $N/lib/thews.cap $N/lib/neck.cap $N/lib/clay.cap $N/lib/flesh.cap $N/lib/palms.cap $N/lib/touch.cap $VISAGE $N/lib/head.cap"
W=research/keel-hair; HAIR="research/keel-cloth/lib/weather.cap $W/lib/fibre.cap $W/lib/curl.cap $W/lib/weathered.cap $W/lib/rod.cap $W/lib/solid.cap $W/lib/skull.cap $W/onto/any_head.cap $W/lib/style.cap $W/lib/beard.cap $W/lib/groom.cap $W/lib/catalogue.cap $W/onto/athlete.cap $W/onto/picker.cap"      # what its own sources.sh calls ONTO
PHOTO="$BODY $N/lib/camera.cap $N/lib/paints.cap $N/lib/hide.cap $N/lib/belly.cap $N/lib/tail.cap $N/lib/tresses.cap $HAIR $N/lib/barber.cap $N/lib/person_parts.cap $N/lib/felt.cap $N/lib/tailor.cap $N/lib/shod.cap $N/lib/oval.cap $N/lib/moves.cap $N/lib/gait.cap $N/lib/gear.cap $N/lib/person.cap $N/lib/borne.cap $N/lib/plays.cap $N/lib/tape.cap $N/lib/outline.cap $N/holding/holding.cap $N/holding/three.cap $N/lib/sports.cap $N/lib/scenes.cap $N/lib/anyone.cap $N/lib/likeness.cap"
# No furniture and no materials: with everything known about sixty timbers and metals in it, no program about people is small enough for the compiler.
ALL_=$PHOTO; PHOTO=""; for f in $ALL_; do case "$f" in research/keel-materials/*|*/wood.cap|*/maker.cap|*/room.cap|*/grain.cap) ;; */darkroom.cap) PHOTO="$PHOTO $N/lib/aside.cap";; *) PHOTO="$PHOTO $f";; esac; done
# The compiler takes a program of a certain size and no more, and everything above is close to it. So a program with more of its own leaves out what it does not use:
#   $(without "likeness feeling")        $PHOTO, but for those files
without() { kept_=""; for f in $PHOTO; do case " $1 " in *" $(basename "$f" .cap) "*) ;; *) kept_="$kept_ $f";; esac; done; echo "$kept_"; }
PULLS="$N/lib/pulls.cap"                                                # which muscles work when: after $PHOTO
EASEL="$N/lib/easel.cap"                                                # a body in plain clay: after $PHOTO
TRAINING="$N/training/frame.cap $N/training/able.cap $N/training/doing.cap $N/training/roles.cap"                                # what training does to somebody, and what they can then do: after $PHOTO or $LEAN_
# People alone, for the largest programs.
LEAN_="$(without "likeness outline feeling")"
TRAINED="$LEAN_ $TRAINING"                                                  # the same, for a program about nothing else
MATCHES=""; for f in $LEAN_; do case "$f" in */lib/tape.cap) ;; *) MATCHES="$MATCHES $f";; esac; done; MATCHES="$MATCHES $N/lib/matches.cap"         # two people and a ball, mid-game: in place of $PHOTO
# Keel football's match: its sides, and players written out for a stadium.
MATCH_="$LEAN_ $TRAINING $N/lib/carry.cap $N/football/moves/form.cap $N/football/moves/play.cap $N/football/moves/kicks.cap $N/football/moves/against.cap $N/football/moves/signals.cap $N/football/moves/taken.cap $N/football/moves/footy.cap $N/football/match/theirs.cap $N/football/match/squad.cap $N/football/match/footing.cap"
MOVER_=""; for f in $MATCH_; do case "$f" in */lib/touch.cap|*/lib/tape.cap) ;; *) MOVER_="$MOVER_ $f";; esac; done      # with these, which it does not use, it is past the limit
MOVER_="$MOVER_ $N/crowd/lib/bundle.cap $N/football/match/moments.cap $N/football/match/apart.cap"                                # the same players written out with their bones, to be moved
CROWD="$N/lib/carry.cap $N/crowd/lib/fan.cap $N/crowd/lib/bundle.cap $N/crowd/lib/flock.cap"      # who comes to watch, written out the same way: after $LEAN_
