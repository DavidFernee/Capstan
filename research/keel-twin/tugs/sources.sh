# Which files draw the steam tug. Sourced after ../sources.sh and ../tallships/sources.sh; $N is research/keel-twin.
# What the tall ships share, without the ships themselves: all of it together is more than one program may hold.
TUGS="$(echo $TALLSHIPS | tr ' ' '\n' | grep -v "^$N/tallships/\|/sail/report.cap\|/sail/figures.cap" | tr '\n' ' ') $N/lib/sail/plan.cap $N/tugs/wattle.cap $N/tugs/wattle_engine.cap $N/lib/sail/hands.cap $N/tugs/wattle_crew.cap"
