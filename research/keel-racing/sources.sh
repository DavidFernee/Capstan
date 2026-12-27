# Which files make up each program. Sourced by check.sh and page.sh; $R is this folder.
racing_sources() { local mine=${N:-}; N=research/keel-twin; . "$N/sources.sh"
  STABLE="$HORSES $R/lib/stable.cap"                                     # horses in their tack, nobody on them
  HEARD="$HOOFS $R/lib/stable.cap"                                       # and what they sound like
  N=$mine; }
make_() { out=$1; shift; build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$R/build/$out" "$@" && chmod 700 "$R/build/$out"; }
# The team knit in keel-cloth/onto/knit.cap mixes && and || without brackets, which --strict refuses; keel-cloth builds it without, and so do we. A whole person is more than the native compiler
# takes in one program (250,000 pieces), so these go by way of C.
make_people_() { out=$1; shift; rm -f "$R/build/$out"; build/capstanc build --release --root . -o "$R/build/$out.c" "$@" && tools/capstan-cc -O1 -std=gnu11 -w -Iruntime "$R/build/$out.c" -o "$R/build/$out" -lm; }
racing_people() { local mine=${N:-}; N=research/keel-athletes; . "$N/sources.sh"
  RIDERS="$(leaving "scenes sports three crowd feeling tape touch gait outline likeness holding" $LEAN_) $R/lib/perch.cap"      # whole people who sit on a horse
  N=$mine; }
GROUNDS="research/keel-k7/lib/materials/materials.cap research/keel-k7/lib/core/noise.cap research/keel-k7/lib/core/mesh.cap research/keel-k7/lib/motion/skeleton.cap $R/lib/grounds.cap $R/lib/flemington.cap $R/lib/fittings.cap"      # stands, lawns and posts
