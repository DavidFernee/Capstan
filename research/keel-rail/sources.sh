# Which files make up each program. $R is this folder, $N the twins'.
R=research/keel-rail; N=research/keel-twin
DRIVING="$N/lib/science/real.cap $R/lib/driving.cap $R/lib/crumple.cap $R/lib/pileup.cap $R/lib/wreck.cap $R/lib/route.cap"
# What makes the page's shapes: carriages, the parts of stations, Flinders Street.
baking() { . $N/sources.sh; BAKING="$DRAWING $N/lib/science/sun.cap $N/lib/buildings/builder.cap $R/lib/finishes.cap $N/lib/rail/stock.cap $N/lib/rail/way.cap $N/metro/fleet.cap $N/metro/stations.cap $N/metro/flinders.cap $N/lib/rail/halt.cap $N/lib/buildings/walk.cap $R/lib/grand.cap"; BAKING=$(printf '%s' "$BAKING" | sed "s|[^ ]*/people/made\.cap|$N/lib/yard/no_made.cap|;s| [^ ]*/people/made_from\.cap||;s| [^ ]*/yard/aboard\.cap||;s| [^ ]*/navy/ships\.cap||"); }          # nobody is drawn here, and the crew tables' names clash with the buildings'
