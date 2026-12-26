# Which files make up each program. Sourced by check.sh; $S is this folder, $N the digital twins' (whose sources.sh names its own parts). All Capstan.
. research/keel-twin/sources.sh
# The reference renderer and what it needs, without the ships, aircraft and quick renderer: those share names with the clothes.
TRACING="$SCIENCE $N/lib/science/roots.cap $MESH $PIXELS $N/lib/render/coats.cap $N/lib/water/sea.cap $N/lib/land/turf.cap $N/lib/land/ground.cap $N/lib/render/scene.cap $N/lib/render/tree.cap $N/lib/render/spin.cap $N/lib/render/estate.cap $N/lib/land/sward.cap $N/lib/render/kit.cap $N/lib/buildings/fabric.cap $N/lib/render/floods.cap $N/lib/render/heaven.cap $N/lib/render/path.cap $N/lib/render/clean.cap"
SPORT="$TRACING $N/lib/science/sun.cap $S/lib/ball.cap $S/lib/oval.cap $S/lib/pitch.cap $S/lib/bodies.cap $S/lib/audience.cap $S/lib/bowl.cap $S/lib/marks.cap $S/lib/stand.cap $S/lib/fronts.cap $S/lib/landmarks.cap $S/lib/shells.cap $S/lib/cameras.cap $S/lib/cricket.cap $S/lib/stadium.cap $S/lib/showground.cap $S/venues/australia.cap $S/lib/scenes.cap $S/lib/frame.cap $S/lib/figure.cap $S/lib/moving.cap $S/lib/shoot.cap"
ATHLETICS="$SPORT $S/lib/track.cap $S/venues/athletics.cap"                # running tracks: in place of $SPORT
FILMING="$SPORT $S/lib/filming.cap"                                       # for the programs that draw a film: film_photo and play_photo
