# Which files make up each program. Sourced by check.sh; $M is this folder. Everybody and everything but the clothes comes from research/keel-athletes, unchanged.
N=research/keel-athletes; . "$N/sources.sh"; N=research/keel-athletes
# Its colours, with one line added to `kit_look` as it is read: a cloth numbered 40 or more is asked for in lib/cottons. A copy made each time, so that what changes there changes here.
sed 's|^export void kit_look(.*{$|&\n    if(c.cloth>=40){modern_look(p,k,c,s,gx,gy,gz,foot,near);return;}|' "$N/lib/paints.cap" > "$M/build/paints.cap"
grep -q modern_look "$M/build/paints.cap" || { echo "FAIL: kit_look has changed; sources.sh must be mended"; exit 1; }
PEOPLE=""; for f in $PHOTO; do case "$f" in */matches.cap|*/sports.cap|*/outline.cap|*/easel.cap) ;; "$N/lib/paints.cap") PEOPLE="$PEOPLE $M/build/paints.cap";; *) PEOPLE="$PEOPLE $f";; esac; done
MODERN="$PEOPLE $M/lib/hanging.cap $M/lib/shirt.cap $M/lib/cottons.cap $M/lib/drops.cap $M/lib/fewer.cap"
