# Which files make up each program. Sourced by check.sh; $N is this folder.
rowing_sources() { local mine=$N; N=research/keel-athletes; . $N/sources.sh; N=$mine; ROWS="$BRAWN $N/lib/shell.cap $N/lib/seated.cap $N/lib/stroke.cap"; }
