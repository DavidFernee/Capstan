# Which files make up each program. Sourced by check.sh; $N is this folder.
REAL="research/keel-twin/lib/science/real.cap"
SAILING="$REAL $N/lib/rows.cap $N/lib/foils.cap $N/lib/boat.cap $N/lib/fleet.cap $N/lib/sailor.cap $N/lib/watch_on_deck.cap $N/lib/crew_aboard.cap $N/lib/errands.cap"
T="$N/programs/tester.cap"
ABLE="$N/programs/able.cap"      # nobody is asked for more than a body can do
BELAYS="research/keel-k7/lib/materials/materials.cap research/keel-k7/lib/core/noise.cap research/keel-k7/lib/core/mesh.cap $N/lib/belaying.cap"      # a line on a pin: whole numbers, for any ship
ALOFT="$N/lib/rows.cap $N/lib/ratlines.cap $N/lib/gaskets.cap $N/lib/clips.cap $N/lib/up_the_ratlines.cap $N/lib/over_the_rail.cap $N/lib/to_the_yard.cap"      # the first three are whole numbers, for any ship
THROWS="research/keel-k7/lib/physics/bight.cap $N/lib/throwing.cap"      # a line coiled, thrown and caught: whole numbers, with keel-k7 core/mesh, for any ship
MOORS="$THROWS $N/lib/bollard.cap $N/lib/bitts.cap"      # the eye of a mooring line over a bollard and off again, and her end of it made fast on a pair of bitts: the same
FENDS="$THROWS $N/lib/fendering.cap"      # a fender put out over the rail and got in again: the same
LEADS="$THROWS $N/lib/leading.cap"      # a mooring line led out, round and in again, ready to throw: the same
READIES="$LEADS $N/lib/ready_line.cap"      # that line, got ready and then thrown: the same
PIN_SIDE="$N/lib/belaying.cap $N/lib/at_the_pin.cap"
# People: the athletes' bones and hands and no flesh, for measuring how somebody is placed; then everything it takes to draw them; and the same with somebody walking.
body_sources() { local mine=$N; N=research/keel-athletes; . $N/sources.sh; N=$mine; DINGHY="$N/lib/rows.cap $N/lib/foils.cap $N/lib/boat.cap $N/lib/fleet.cap $N/lib/sailor.cap $N/lib/in_the_dinghy.cap"; PLACED="$MOVING $N/lib/berths.cap"; STEPS="research/keel-athletes/lib/footwork.cap research/keel-athletes/lib/bearing.cap $N/lib/crossing.cap"; WALKING="$PLACED $STEPS"; DRAWN="$(N=research/keel-athletes; without "likeness feeling matches outline easel tape sports touch gait scenes three crowd plays") $N/lib/berths.cap $N/lib/drawn.cap $T";
    # The compiler takes a program of a certain size and no more, so one that draws somebody walking takes only the lines of the athletes' gait that their footwork asks for, and draws a plain figure and no finished person.
    mkdir -p "$N/build"; grep -E "^(export )?(const )?(int|void|P3|List<int>|List<P3>) (flat_way_|left_of_|hangs_|soft_step_|swung_arm_|bridged_|thigh_most_|si64_|co64_|four_|then_three_|at_speed_|G_|GT)[(=]" research/keel-athletes/lib/gait.cap > "$N/build/bits_of_gait.cap"; PLAINLY="$(for f in $DRAWN; do case "$f" in */borne.cap|*/anyone.cap) ;; *) echo "$f";; esac; done)"; SEEN_WALKING="$PLAINLY $N/build/bits_of_gait.cap $STEPS"; }
