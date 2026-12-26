# Which files make up each program. Sourced by check.sh; $H is this folder, and N the twins', whose own lists are wanted first.
. "$N/sources.sh"
FIGURES_1940="$N/lib/science/real.cap $N/lib/science/quantity.cap $N/lib/air/flight.cap $H/lib/kites.cap $H/lib/performance.cap"
FOUGHT="$H/lib/airborne.cap $H/lib/pilot.cap $H/lib/ordnance.cap $H/lib/patterns.cap $H/lib/bail_out.cap $H/lib/gunners.cap $H/lib/combat.cap"
FOUGHT_1940="$FIGURES_1940 $FOUGHT"
DRAWN_1940="$DRAWING $N/lib/air/flight.cap $N/lib/air/rotor.cap $N/lib/air/whirl.cap $N/lib/air/airframe.cap $N/lib/air/pose.cap $H/lib/kites.cap $H/lib/performance.cap $H/lib/paint.cap $H/lib/skin.cap $H/lib/drawn.cap $H/lib/aircrew.cap $H/lib/silk.cap $H/lib/eight.cap"
FILMED_1940="$DRAWN_1940 $FOUGHT"
