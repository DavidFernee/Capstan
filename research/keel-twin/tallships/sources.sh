# Which files make up the tall ship programs. Sourced by tallships/check.sh after ../sources.sh; $N is research/keel-twin.
# Tall ship replicas: hull tables from K7 (#1219), timbers from keel-materials (#1350).
M=research/keel-materials/lib
TALLSHIPS="$DRAWING $M/record.cap $M/origins.cap $M/stuffs.cap $M/timbers.cap $M/makings.cap $M/load.cap $M/crosswise.cap $M/replicas.cap $K/ships/hull.cap $K/ships/fittings.cap $K/ships/rigging.cap $N/lib/sail/cloth.cap $N/lib/sail/lines.cap $N/lib/sail/tallship.cap $N/lib/sail/trim.cap $N/lib/sail/iron.cap $N/lib/sail/drawn.cap $N/lib/sail/outfit.cap $N/lib/sail/make.cap $N/lib/sail/report.cap $N/lib/sail/figures.cap $N/tallships/duyfken.cap $N/tallships/endeavour.cap $N/tallships/lady_nelson.cap $N/tallships/notorious.cap $N/tallships/james_craig.cap $N/tallships/soren_larsen.cap $N/tallships/leeuwin.cap $N/tallships/one_and_all.cap $N/tallships/windeward_bound.cap $N/tallships/young_endeavour.cap $N/tallships/southern_swan.cap $N/tallships/julie_burgess.cap $N/tallships/rhona_h.cap $N/tallships/yukon.cap $N/tallships/derwent_hunter.cap $N/tallships/south_passage.cap $N/tallships/fleet.cap"
# The same ships sailing live, in keel-k7's renderer. SAILING is what the page runs; PACKING makes what it draws.
C=research/keel-k7/capstan
PACKING="$TALLSHIPS $K/core/lighten.cap $C/pack_out.cap"
SAILING="$(python3 research/keel-k7/sources.py game | sed 's| [^ ]*/trace.cap||') $N/lib/sail/make.cap $N/lib/sail/underway.cap"
