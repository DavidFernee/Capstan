# Which files make up each program. Sourced by check.sh; $N is this folder.
rowing_sources() { local mine=$N; N=research/keel-athletes; . $N/sources.sh; N=$mine
  SEATS="$N/lib/shell.cap $N/lib/seated.cap"
  ROWS="$BRAWN $N/lib/rowers.cap $SEATS $N/lib/stroke.cap"                                       # after $SKILLED: nobody drawn
  WATER="research/keel-physics/lib/number.cap research/keel-physics/lib/splash.cap"             # what the blades and hulls do to it: before $ROWS
  CREWS="$(without "outline scenes likeness crowd feeling tape touch gait holding ready three sports moments veins") research/keel-athletes/lib/plain_arms.cap $FITTED research/keel-athletes/training/frame.cap research/keel-athletes/training/able.cap $N/lib/rowers.cap $SEATS"; }      # whole people, sitting in boats
