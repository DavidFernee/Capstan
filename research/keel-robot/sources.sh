# Which files make up each program. Sourced by check.sh and film.sh; $N is this folder.
R=$N; N=research/keel-physics; . "$N/sources.sh"; N=$R
ROBOT="$TESTS research/keel-movement/lib/movement.cap research/keel-movement/lib/carry_asked.cap research/keel-movement/lib/whistle_asked.cap research/keel-movement/lib/bach.cap research/keel-movement/lib/bach_passages.cap $N/lib/frame.cap $N/lib/plan.cap $N/lib/guard.cap $N/lib/carry.cap $N/lib/piping.cap $N/lib/whistle_stand.cap $N/lib/player.cap $N/lib/ground.cap $N/lib/clearance.cap $N/lib/keyboard.cap $N/programs/stage.cap"
