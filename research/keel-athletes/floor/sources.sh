# People doing yoga and Pilates in real clothes. Sourced by check.sh, from the top of the repository, after its own sources.sh, in a subshell: keel-wardrobe's sources.sh gives names of its own.
#   ( . "$N/floor/sources.sh"; make_ mat $MAT "$N/floor/programs/mat.cap" )
# The people and their poses are ON_A_MAT; the clothes, and the paints that know the clothes' cloth, are what keel-wardrobe's DANCED has and ON_A_MAT has not.
. research/keel-wardrobe/sources.sh; N=research/keel-athletes
MAT=""; for f in $ON_A_MAT; do case $f in */floor/lib/class.cap) ;; "$N/lib/paints.cap") MAT="$MAT $M/build/paints.cap";; *) MAT="$MAT $f";; esac; done
for f in $DANCED; do case " $MAT " in *" $f "*) ;; *) case $f in */lib/points.cap|*/no_gear.cap|*/kits.cap) ;; *) MAT="$MAT $f";; esac;; esac; done
# Everybody here is barefoot and nobody has a ball, and with those it would be past the compiler's limit on size: their makers are left out of copies, made each time.
# without_ FROM TO FUNCTION LINE: a copy in which LINE stands for that function, which begins a line there and whose other lines are indented.
without_() { mkdir -p "$N/build"; grep -q "^export [A-Za-z]* $3(" "$1" || { echo "FAIL: $3 has moved; floor/sources.sh must be mended"; exit 1; }
    awk -v f="$3" -v l="$4" '$0 ~ "^export [A-Za-z]* " f "\\(" {print l;out=1;next} /^[^ }]/{out=0} !out' "$1" > "$2.$$" && mv "$2.$$" "$2"; }
without_ "$N/lib/shod.cap" "$N/build/unshod.cap" shoe_on 'export Carved shoe_on(Physique _b,Rig _r,int _i,Shoe _w){return carved();}'
without_ "$M/build/paints.cap" "$N/build/no_ball.cap" ball_look "$(grep -o '^export void ball_look([^)]*){' "$M/build/paints.cap")}"
MAT=$(for f in $MAT; do case $f in "$N/lib/shod.cap") echo "$N/build/unshod.cap";; "$M/build/paints.cap") echo "$N/build/no_ball.cap";; *) echo "$f";; esac; done)
MAT="$MAT $D/lib/close_dress.cap $N/floor/lib/class.cap"
