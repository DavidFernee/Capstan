# Which files make up each program. $N is this folder. The dancer, her dance and her stage are keel-swan's, whole; only what draws her is ours.
LIVE_=$N; N=research/keel-swan; . "$N/sources.sh"; N=$LIVE_
DANCER=""; for f in $STAGE; do case "$f" in */keel-athletes/lib/viewing.cap|*/keel-athletes/lib/moments.cap|*/keel-athletes/holding/ready.cap) ;; *) DANCER="$DANCER $f";; esac; done
LIVE="$DANCER $RECORDED $N/lib/live.cap $N/lib/cut.cap"
S_=research/keel-stave/lib; STAVE="$S_/body.cap $S_/score.cap $S_/whole.cap $S_/apart.cap $S_/perform.cap $S_/write.cap"                 # reads a typed score: a program of its own
