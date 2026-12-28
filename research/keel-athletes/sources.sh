# Which files make up each program. Sourced by check.sh and draft.sh; $N is this folder.
HERE_=$N; N=research/keel-furniture; . "$N/sources.sh"; N=$HERE_; . research/keel-visage/sources.sh                 # the light tracer's polish, the tree, shapes and timber come from Keel's furniture
# Of all that, a picture of people needs only shapes, dice, colours, the polish and the tree: whole rooms and the science of materials took a program with hair in it past the
# compiler's limit on size. A program that puts people in a room adds what it wants of $FURNISHED, which is the rest of what used to come with them.
LENT="research/keel-k7/lib/core/noise.cap research/keel-k7/lib/core/mesh.cap research/keel-k7/lib/materials/materials.cap research/keel-twin/lib/science/real.cap research/keel-furniture/lib/carved.cap lib/shroud/geom.cap lib/shroud/color.cap lib/shroud/path.cap lib/shroud/raster.cap lib/shroud/png.cap research/keel-furniture/lib/glade.cap research/keel-furniture/lib/polish.cap"
FURNISHED=""; for f in $PICTURES; do case "$f" in */seats.cap|*/tables.cap|*/storage.cap|*/plans.cap|*/levant.cap|*/stations.cap|*/camp.cap|*/horselines.cap|*/railway.cap|*/wells.cap|*/dressing.cap|*/workshops.cap|*/workrooms.cap|*/piano.cap|*/wanted.cap|*/settings.cap|*/suites.cap) ;; *) case " $LENT " in *" $f "*) ;; *) FURNISHED="$FURNISHED $f";; esac;; esac; done
NEEDED="$LENT"
HANDS=""; for f in bones sinews living will complexion skin worn; do HANDS="$HANDS research/keel-hands/lib/$f.cap"; done      # the hand every body wears
BODY="$NEEDED $HANDS $N/lib/build.cap $N/lib/rig.cap $N/lib/thews.cap $N/lib/neck.cap $N/lib/clay.cap $N/lib/fat.cap $N/lib/swaying.cap $N/lib/swell.cap $N/lib/lungs.cap $N/lib/breath.cap $N/lib/flesh.cap $N/lib/palms.cap $N/lib/touch.cap $VISAGE $N/lib/head.cap"
W=research/keel-hair; HAIR="research/keel-cloth/lib/weather.cap $W/lib/fibre.cap $W/lib/curl.cap $W/lib/weathered.cap $W/lib/rod.cap $W/lib/solid.cap $W/lib/moving.cap $W/lib/skull.cap $W/onto/any_head.cap $W/lib/style.cap $W/lib/beard.cap $W/lib/groom.cap $W/lib/catalogue.cap $W/onto/athlete.cap $W/onto/swings.cap $W/onto/face.cap $W/onto/picker.cap"      # what its own sources.sh calls ONTO
PHOTO="$BODY $N/lib/camera.cap $N/lib/sheet.cap $N/lib/skin_tone.cap $N/lib/paints.cap $N/lib/balls.cap $N/lib/no_slipper.cap $N/lib/no_knit.cap $N/lib/hide.cap $N/lib/veins.cap $N/lib/blade.cap $N/lib/belly.cap $N/lib/relief.cap $N/lib/tail.cap $N/lib/tresses.cap $HAIR $N/lib/whiskers.cap $N/lib/face_table.cap $N/lib/own_face.cap $N/lib/barber.cap $N/lib/person_parts.cap $N/lib/felt.cap $N/lib/cloth_rules.cap $N/lib/tailor.cap $N/lib/shod.cap $N/lib/swim_cap.cap $N/lib/suit.cap $N/lib/pressed.cap $N/lib/oval.cap $N/lib/moves.cap $N/lib/limits.cap $N/lib/swung.cap $N/lib/gait.cap $N/lib/lathe.cap $N/lib/gear.cap $N/lib/person.cap $N/lib/cloth_limbs.cap $N/lib/cloth_skirts.cap $N/lib/cloth_near.cap $N/lib/cloth_moving.cap $N/lib/creases.cap $N/lib/borne.cap $N/lib/plays.cap $N/lib/moments.cap $N/lib/tape.cap $N/lib/girths.cap $N/lib/outline.cap $N/holding/holding.cap $N/holding/ready.cap $N/holding/three.cap $N/lib/posing.cap $N/lib/sports.cap $N/lib/viewing.cap $N/lib/scenes.cap $N/lib/anyone.cap $N/lib/at_ease.cap $N/lib/likeness.cap"
# How the clothes of people who are carried keep out of hands, legs and each other as they move, and how skirts swing (lib/cloth_moving), is in it since people number 5. It takes about a second a pose. A program with no room or time for it leaves it out: $(without "cloth_moving").
# A list that had them out has them put back by $(ruled FILES...).
ruled() { kept_=""; for f in "$@"; do case "$f" in */lib/no_cloth.cap) kept_="$kept_ $N/lib/cloth_limbs.cap $N/lib/cloth_skirts.cap $N/lib/cloth_moving.cap";; *) kept_="$kept_ $f";; esac; done; echo "$kept_"; }
# The compiler takes a program of a certain size and no more, and everything above is close to it. So a program with more of its own leaves out what it does not use:
#   $(without "likeness feeling")        $PHOTO, but for those files
#   $(without "creases")                 the same, with no small folds at the joints of close-fitting knit (lib/no_creases)
#   $(without "whiskers")                the same, with stubble painted on and no beards (lib/no_whiskers)
#   $(without "balls")                   the same, for people with no ball (lib/no_balls)
#   $(without "cloth_moving")            the same, with nothing keeping the clothes of people who are carried out of hands, legs and each other (lib/no_cloth)
leaving() {
    gone_=" $1 "; shift; case "$gone_" in *" athlete "*) gone_="$gone_ swings moving still unmoving ";; esac      # hair that swings goes with the hair, and is not needed where nobody is carried
    case "$gone_" in *" anyone "*) gone_="$gone_ at_ease ";; esac; case "$gone_" in *" borne "*) gone_="$gone_ creases no_creases cloth_near no_cloth cloth_moving cloth_skirts cloth_limbs ";; *" cloth_moving "*) gone_="$gone_ cloth_skirts cloth_limbs ";; esac; case "$gone_" in *" tailor "*) gone_="$gone_ cloth_rules ";; esac
    case "$gone_" in *" visage "*|*" head "*|*" person "*) gone_="$gone_ face_table own_face whiskers no_whiskers ";; esac      # faces go with those who wear them
    case "$gone_" in *" plays "*) gone_="$gone_ moments ";; esac; case "$gone_" in *" holding "*) gone_="$gone_ ready ";; esac      # which are made from them
    kept_=""; for f in "$@"; do
        case "$gone_ $f" in *" borne "*) ;; *" cloth_moving "*/lib/cloth_moving.cap) f="$HERE_/lib/no_cloth.cap";; *" creases "*/lib/creases.cap) f="$HERE_/lib/no_creases.cap";; esac
        case "$gone_ $f" in *" balls "*/lib/balls.cap) f="$HERE_/lib/no_balls.cap";; *" whiskers "*/lib/whiskers.cap) f="$HERE_/lib/no_whiskers.cap";; esac
        case "$gone_" in *" $(basename "$f" .cap) "*) continue;; esac
        case "$f$gone_" in */swings.cap*" borne "*) f="research/keel-hair/onto/still.cap";; */keel-hair/lib/moving.cap*" borne "*) f="research/keel-hair/lib/unmoving.cap";; esac
        kept_="$kept_ $f"
    done; echo "$kept_"
}
without() { leaving "$1" $PHOTO; }
#   $(calm FILES...)                     those files, but for hair that swings: for people written out with their bones, whose hair goes with the head
calm() { kept_=""; for f in "$@"; do case "$f" in */keel-hair/onto/swings.cap) f=research/keel-hair/onto/still.cap;; */keel-hair/lib/moving.cap) f=research/keel-hair/lib/unmoving.cap;; esac; kept_="$kept_ $f"; done; echo "$kept_"; }
# People and how they walk, run and are carried, with every hair and garment, but no sport: $PHOTO is now so near that size that a program with more than a page of its own should start from this.
PEOPLE=$(without "sports ready three moments scenes likeness tape girths outline")
#   $(bald FILES...)  $(hairless "likeness")
# The same with nobody's hair, for a program that dresses people and draws none of them.
bald() { bald_=""; for f in $(leaving "curl weathered rod solid skull any_head style beard groom catalogue athlete face picker barber" "$@"); do case "$f" in */tresses.cap) bald_="$bald_ $HERE_/lib/no_hair.cap";; */under_hat.cap) ;; */hat_hair.cap) bald_="$bald_ ${f%hat_hair.cap}hat_no_hair.cap";; *) bald_="$bald_ $f";; esac; done; echo "$bald_"; }
hairless() { bald $(without "$1 weather"); }
#   $(bare FILES...)                     those files, but for the furniture and materials, which are about a seventh of it, and with lib/points in place of the ships' mesh: for people and nothing round them
bare() { kept_=""; for f in "$@"; do case "$f" in research/keel-materials/*|*/keel-k7/lib/materials/materials.cap|*/wood.cap|*/maker.cap|*/room.cap|*/grain.cap|*/no_timber.cap) ;; */darkroom.cap) kept_="$kept_ $N/lib/aside.cap";; */keel-k7/lib/core/mesh.cap) kept_="$kept_ $N/lib/points.cap";; *) kept_="$kept_ $f";; esac; done; echo "$kept_"; }
#   $(blind FILES...)                    those files, but for the camera's following of light and the drawing of shapes and lettering, another tenth: for people written out, with no picture made
blind() { kept_=""; for f in "$@"; do case "$f" in */shroud/geom.cap|*/shroud/path.cap|*/shroud/color.cap|*/shroud/png.cap|*/shroud/raster.cap|*/lib/polish.cap) ;; */keel-athletes/lib/camera.cap) kept_="$kept_ $N/lib/shutter.cap";; *) kept_="$kept_ $f";; esac; done; echo "$kept_"; }
#   $(boatless FILES...)                 those files, with only the points of Keel's geometry, and none of the ships' boxes, ropes and meshes
boatless() { dry_=""; for f in "$@"; do case "$f" in */core/mesh.cap) dry_="$dry_ $HERE_/lib/points.cap";; *) dry_="$dry_ $f";; esac; done; echo "$dry_"; }
#   $(unarmed FILES...)                  those files, but for sports gear and how it is held: for people who play nothing
unarmed() { kept_=""; for f in "$@"; do case "$f" in */holding/holding.cap|*/holding/ready.cap) ;; */lib/gear.cap) kept_="$kept_ $N/lib/no_gear.cap";; *) kept_="$kept_ $f";; esac; done; echo "$kept_"; }
# Only what moves somebody: the bones, the hands that hold things, breath and every movement, and no flesh, face, hair or clothes. For a program that measures and draws nobody.
MOVING=$(without "viewing png neck swell flesh touch ear visage measured settle feeling folk crowd head blade belly relief tail tresses weather curl weathered rod solid skull any_head style beard groom catalogue athlete face picker barber person_parts felt tailor shod swim_cap suit oval person borne tape girths outline scenes anyone likeness")
# Bodies and faces with no hair or clothes on: for measuring or looking at the shape of somebody.
BODIES=$(without "viewing touch feeling weather curl weathered rod solid skull any_head style beard groom catalogue athlete face picker barber tailor shod swim_cap suit oval gait gear person borne holding ready three sports scenes anyone likeness")
# Whole people, dressed, in the poses of plays.cap and not the measured movements.
DRESSED=$(without "touch feeling crowd gait outline holding ready three sports")
STILLS=$(without "touch feeling crowd gait outline holding ready three sports borne")
FOOTWORK="$N/lib/footwork.cap $N/lib/bearing.cap $N/lib/rising.cap $N/lib/errand.cap"                                           # going along any path, facing any way: after any of these
SQUATS="$N/lifting/named.cap $N/lib/squats.cap"          # the squat, the lunge and a stance with one foot in front, for any sport: after $PULLS and $FOOTWORK
STRETCHED="$N/lib/stretches.cap"                                          # stretches: after $BRAWN and $SQUATS
GROUNDED="$N/lib/grounded.cap"                                         # resting on hands, knees, back or seat, and whether somebody would stay there: after $SQUATS
OFF_THE_BACK="$N/lib/off_the_back.cap $N/lib/off_the_side.cap $N/lib/off_the_front.cap $N/lib/up_again.cap"          # getting up from flat on the back, one hand pushing, from the side, and from however somebody lies: after $GROUNDED
SPENT="$N/lib/spent.cap"                                               # out of breath, hands on the knees: after $GROUNDED
YOGA="$GROUNDED $N/lib/yoga.cap"                                             # yoga poses for any body: after $PULLS, $FOOTWORK and $SQUATS
PILATES="$YOGA $N/lib/pilates.cap"                                       # and Pilates mat exercises
LIFTING="$SQUATS $N/lifting/places.cap $N/training/lifts.cap $STRETCHED"          # lifting weights, and stretching: after $SKILLED $PULLS $FOOTWORK $BRAWN; a program that only draws a lift needs named.cap and gym.cap
DRILLS="$N/lib/drills.cap"                                               # training sessions with witches hats, timed and looked over: after $FOOTWORK and $POSSIBLE
POSSIBLE="$N/lib/possible.cap $N/lib/doable.cap"                                          # whether what somebody did is something a body can do, and the nearest thing that is: after any of these that has holding
PULLS="$N/lib/pulls.cap"                                                # which muscles work when: after $PHOTO
BRAWN="$N/lib/brawn.cap"                                                # what each muscle can do: after $PHOTO, or after $MOVING with nobody drawn
WALKED="$N/lib/stride.cap $N/lib/walked.cap"                           # walking made by the muscles, for each person: after $FOOTWORK and $BRAWN
AFOOT="research/keel-physics/lib/footing.cap $N/lib/afoot.cap"           # anybody on their feet: standing, setting off, walking, turning, stopping, pushed: after $FOOTWORK $BRAWN $WALKED
GESTURES="$N/lib/gestures.cap"           # what hands and heads do as people stand about: talking, folding arms, a phone, waving: after $MOVING and gait
EASEL="$N/lib/easel.cap"                                                # a body in plain clay: after $PHOTO
LAYERS="$N/lib/layers.cap $N/lib/muscles.cap"                                           # how thick the fat is over the muscle: after $PHOTO
PEELED="$BODIES $EASEL $LAYERS"
BYSPORT="$N/lib/bysport.cap"         # what each sport's players are built like: after $PHOTO or $MOVING
SHUFFLE="$N/lib/shuffle.cap"         # going sideways: after any of these. Kept apart because some programs are near the most the compiler takes
MATCHES="$(boatless $(bare $(without "swaying scenes likeness feeling tape girths outline touch crowd borne moments ready veins suit swim_cap"))) $N/lib/plain_arms.cap $N/lib/no_swimmers.cap $N/lib/matches.cap"         # two people and a ball, mid-game: in place of $PHOTO
TRAINING="$N/training/frame.cap $N/training/able.cap $N/training/doing.cap $N/training/breathing.cap $N/training/roles.cap"                                # what training does to somebody, and what they can then do: after $PHOTO or $LEAN_
TRAINED="$(bare $(without "viewing outline scenes anyone likeness crowd feeling tape girths oval touch png borne")) $TRAINING"      # what training does to somebody, and what they can then do: in place of $PHOTO
SKILLED="$MOVING $TRAINING"                                           # the same, for a program that draws nobody
STROKES="$BYSPORT research/keel-physics/lib/number.cap research/keel-physics/lib/splash.cap $N/swimming/lib/crawl.cap $N/swimming/lib/swum.cap $N/swimming/lib/swimmers.cap $N/swimming/lib/wake.cap"      # front crawl through water: after $SKILLED
SWIMMING="$STROKES $N/swimming/lib/walls.cap"                              # and dives, push-offs and turns
SWIMMERS="$(boatless $(without "touch feeling crowd gait outline three sports likeness borne tape scenes plays oval moments ready girths")) $N/lib/no_grass.cap $N/training/frame.cap $N/training/able.cap $STROKES $N/swimming/lib/dressed.cap"      # swimmers to be drawn: in place of $PHOTO
ON_A_MAT="$(without "balls touch feeling crowd outline likeness borne tape scenes oval moments ready girths") $N/lib/no_grass.cap $PULLS $FOOTWORK $LIFTING $N/lifting/gym.cap $PILATES $N/floor/lib/class.cap"      # people drawn doing yoga and Pilates: more than the compiler takes, so whittle.py goes over it first
K_=research/keel-k7/lib; AIR="$K_/materials/materials.cap $K_/core/noise.cap $K_/core/mesh.cap $N/lib/lungs.cap"                  # lungs by themselves, for whoever plays an instrument and needs no body
# People alone, for the largest programs: no furniture and no materials, which with hair and hands take a match past the compiler's limit on size.
LEAN_="$(bare $(without "likeness feeling tape girths outline"))"
# Keel football's match: its sides, and players written out for a stadium.
# Written out with their bones they are moved by whoever reads them, so nothing here keeps their clothes out of their hands as they go (lib/cloth_moving).
MATCH_="$(leaving "png touch crowd cloth_moving" $LEAN_) $TRAINING $N/lib/sender.cap $N/lib/carry.cap $N/football/moves/form.cap $N/football/moves/play.cap $N/football/moves/kicks.cap $N/football/moves/against.cap $N/football/moves/signals.cap lib/std/text.cap $N/lib/figures.cap $N/football/moves/taken.cap $N/football/moves/footy.cap $N/football/match/theirs.cap $N/football/match/side.cap $N/lib/dealt.cap $N/lib/hometown.cap research/keel-cloth/onto/guernsey.cap $N/football/match/squad.cap $N/football/match/taking.cap $N/football/match/footing.cap"
MOVER_="$(calm $(leaving "carry plays moments three sports scenes viewing gear oval breathing suit swim_cap veins creases whiskers relief" $(blind $MATCH_))) $N/lib/no_swimmers.cap $N/lib/plain_arms.cap $N/lib/no_relief.cap $N/football/match/unplayed.cap $N/lib/ease.cap $N/crowd/lib/bundle.cap $N/football/match/moments.cap $N/football/match/sent.cap $N/football/match/apart.cap"                                # the same players written out with their bones, to be moved
GAME_="$N/training/temper.cap $N/football/game/game.cap"                 # a whole match thought out: after $MATCH_
ROAM_="$GAME_ $N/lib/footwork.cap $N/football/game/roam.cap"       # and played by lifelike people: after $MOVER_
# The same with nobody drawn: hair, faces, clothes and pictures left out, to think a match out and work out how everybody in it moves. In place of $MOVER_ and $ROAM_.
ACTS_="$N/football/game/undrawn.cap $N/football/game/acted.cap $(leaving "swell flesh neck palms ear visage measured settle folk head hide veins blade belly relief tail tresses curl weathered rod solid skull any_head style beard groom catalogue athlete face picker barber person_parts felt tailor shod no_swimmers oval person borne scenes anyone dealt hometown ease apart sent bundle squad taking guernsey carry" $MOVER_ $ROAM_) $POSSIBLE $N/football/game/steps.cap $N/football/training/drills.cap"
# One player who has been told what to do, dressed: the other half of that.
DRESSED_="$(leaving "apart" $MOVER_) $N/football/game/acted.cap"
CROWD="$N/lib/sender.cap $N/lib/carry.cap $N/lib/dealt.cap $N/lib/hometown.cap $N/crowd/lib/fan.cap $N/lib/ease.cap $N/crowd/lib/bundle.cap lib/std/text.cap $N/lib/figures.cap research/keel-modern/lib/unpacked.cap $N/crowd/lib/flock.cap"      # who comes to watch, written out the same way: after $LEAN_
# The umpires' whistles in a match, from physics: a program of its own.
P_=research/keel-physics/lib; WHISTLES_="$AIR research/keel-twin/lib/science/real.cap research/keel-furniture/lib/carved.cap $N/lib/sender.cap $P_/orchestra/player.cap $P_/whistle.cap"
RECORDED="lib/std/text.cap $N/lib/figures.cap $N/lib/recording.cap"                                          # a movement in a file of 81 columns kept to what a body can do, for whoever sends one out: after any of these that has holding
