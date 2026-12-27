# People doing yoga and Pilates in real clothes. Sourced by check.sh, from the top of the repository, after its own sources.sh, in a subshell: keel-wardrobe's sources.sh gives names of its own.
#   ( . "$N/floor/sources.sh"; make_ mat $MAT "$N/floor/programs/mat.cap" )
# The people and their poses are ON_A_MAT; the clothes, and the paints that know the clothes' cloth, are what keel-wardrobe's DANCED has and ON_A_MAT has not.
. research/keel-wardrobe/sources.sh; N=research/keel-athletes
MAT=""; for f in $ON_A_MAT; do case $f in */floor/lib/class.cap) ;; "$N/lib/paints.cap") MAT="$MAT $M/build/paints.cap";; *) MAT="$MAT $f";; esac; done
for f in $DANCED; do case " $MAT " in *" $f "*) ;; *) case $f in */lib/points.cap|*/no_gear.cap|*/kits.cap|*/over_dancewear.cap) ;; *) MAT="$MAT $f";; esac;; esac; done
MAT="$MAT $N/floor/lib/class.cap"
