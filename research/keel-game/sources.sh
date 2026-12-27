# The shared game frame. A program lists $GAME_FRAME before its own files. N may be set to the folder this is in, seen from the top of the repository.
N=${N:-research/keel-game}
# What a game that is drawn by the shared renderer has besides: $GAME_STAGE. KEEL_K7 may be set in the same way.
KEEL_K7=${KEEL_K7:-research/keel-k7}
GAME_STAGE="$KEEL_K7/lib/materials/materials.cap $KEEL_K7/lib/core/noise.cap $KEEL_K7/lib/core/mesh.cap $N/lib/sea.cap $N/lib/stage.cap"
GAME_FRAME="lib/std/text.cap $N/lib/save.cap $N/lib/clock.cap $N/lib/controls.cap $N/lib/tape.cap $N/lib/world.cap $N/lib/camera.cap $N/lib/frame.cap $N/lib/sketch.cap $N/lib/trial.cap"
