# The shared game frame. A program lists $GAME_FRAME before its own files. N may be set to the folder this is in, seen from the top of the repository.
N=${N:-research/keel-game}
GAME_FRAME="lib/std/text.cap $N/lib/save.cap $N/lib/clock.cap $N/lib/controls.cap $N/lib/tape.cap $N/lib/world.cap $N/lib/camera.cap $N/lib/frame.cap $N/lib/sketch.cap $N/lib/trial.cap"
