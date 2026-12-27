# Which files make up each program. Sourced by check.sh and page.sh; $R is this folder.
racing_sources() { local mine=${N:-}; N=research/keel-twin; . "$N/sources.sh"
  STABLE="$HORSES $R/lib/stable.cap"                                     # horses in their tack, nobody on them
  N=$mine; }
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$R/build/$out" "$@"; chmod 700 "$R/build/$out"; }
# The team knit in keel-cloth/onto/knit.cap mixes && and || without brackets, which --strict refuses; keel-cloth builds it without, and so do we.
make_people_() { out=$1; shift; build/capstanc-native native --release --root . --rt lib/native/rt.cap -o "$R/build/$out" "$@"; chmod 700 "$R/build/$out"; }
racing_people() { local mine=${N:-}; N=research/keel-athletes; . "$N/sources.sh"
  RIDERS="$(without "outline scenes likeness crowd feeling tape touch gait holding three sports") $R/lib/perch.cap"      # whole people who sit on a horse
  N=$mine; }
GROUNDS="research/keel-k7/lib/materials/materials.cap research/keel-k7/lib/core/noise.cap research/keel-k7/lib/core/mesh.cap research/keel-k7/lib/motion/skeleton.cap $R/lib/grounds.cap $R/lib/flemington.cap $R/lib/fittings.cap"      # stands, lawns and posts
