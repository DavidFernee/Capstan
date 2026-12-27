#!/bin/sh
# Makes Flotsam's page, build/flotsam.html. After `make native` and `pip install ziglang`, from anywhere.
#   research/keel-game/flotsam/make.sh
set -eu
cd "$(dirname "$0")/../../.."; F=research/keel-game
SKY='{sun:[-.55,.5,.67],sunlight:[3.1,2.75,2.3],cover:.38,storm:0,dust:0,ground:[.05,.09,.11],thick:.00022,wind:[3,0,1],wetair:.1}' \
    $F/page.sh flotsam Flotsam "Flotsam" "Arrow keys or WASD row the dinghy. Pick up crates and keep clear of the ferries. C changes the view, and dragging looks round." \
    $F/programs/flotsam.cap $F/flotsam/stroke.cap $F/flotsam/forms.cap $F/flotsam/seen.cap
