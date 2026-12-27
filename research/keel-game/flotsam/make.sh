#!/bin/sh
# Makes Flotsam's page, build/flotsam.html. After `make native` and `pip install ziglang`, from anywhere.
#   make.sh                          with the rower, if ROWER is OUT/5281, less its endings: they are large, so they are not in the repository
#   make.sh seats                    works out again how the rower sits through a stroke (flotsam/stroke.cap): a minute
#   make.sh rower BUILT OUT          makes the rower: BUILT is what research/keel-people/make.sh made. About ten minutes and 6 GB
set -eu
cd "$(dirname "$0")/../../.."; F=research/keel-game
# Number, a woman, and where her people are from (keel-visage's lib/folk): an invented person, and in no other picture.
who="5281 1 2 15"
seats() {
    N=research/keel-athletes; . $N/sources.sh; . research/keel/making.sh; mkdir -p build
    made build/seats $(leaving "scenes sports three" $LEAN_) $CROWD research/keel-rowing/lib/shell.cap research/keel-rowing/lib/seated.cap $F/flotsam/seats.cap
    build/seats $who "$1"
}
case "${1:-page}" in
seats) seats cap > build/stroke.cap; mv build/stroke.cap $F/flotsam/stroke.cap;;
rower) mkdir -p "$3/ways"; seats ways > "$3/ways/${who%% *}.kfg"; echo "$who" | WAYS="$3/ways" research/keel-people/people.sh "$2" "$3";;
page)
    # From low on the left, so that the sun is on the water ahead. Clear air, and a breeze.
    SKY='{sun:[-.55,.5,.67],sunlight:[3.1,2.75,2.3],cover:.38,storm:0,dust:0,ground:[.05,.09,.11],thick:.00022,wind:[3,0,1],wetair:.1}' \
    PEOPLE="${ROWER:+1200:$ROWER}" $F/page.sh flotsam Flotsam "Flotsam" "Arrow keys or WASD row the dinghy. Pick up crates and keep clear of the ferries. C changes the view, and dragging looks round." \
        $F/programs/flotsam.cap $F/flotsam/stroke.cap $F/flotsam/forms.cap $F/flotsam/seen.cap;;
esac
