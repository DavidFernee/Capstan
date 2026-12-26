# Which files make up each program. $N is this folder. The dancer, her dance and her stage are keel-swan's, whole; only what draws her is ours.
LIVE_=$N; N=research/keel-swan; . "$N/sources.sh"; N=$LIVE_
DANCER=""; for f in $STAGE; do case "$f" in */keel-athletes/lib/viewing.cap) ;; *) DANCER="$DANCER $f";; esac; done
LIVE="$DANCER $N/lib/live.cap $N/lib/cut.cap"
