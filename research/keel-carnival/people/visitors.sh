#!/bin/sh
# People for the fairground, from Keel's shared libraries: bodies and faces (keel-athletes, keel-visage), hands (keel-hands), eating (keel-eating), and keel-k7's way of writing a person down.
#   people/visitors.sh TREE OUT_FOLDER       TREE has research/keel-eating (#1400), whose people these are. Some five minutes on four cores. Then web/bake.sh OUT_FOLDER.
# Nothing of theirs is copied here: when those libraries change, run this again.
set -eu
H=$(cd "$(dirname "$0")" && pwd); T=$(cd "$1" && pwd); mkdir -p "$2"; O=$(cd "$2" && pwd); cd "$H/../../.."; R=$PWD; K=research/keel-k7; C=$R/build/capstanc; mkdir -p $K/build/carnival $T/build/crew
$C build --strict --release --root . -o $K/build/joints.c $(python3 $K/sources.py joints); cc -O2 -std=gnu11 -w -Iruntime $K/build/joints.c -o $K/build/joints -lm; $K/build/joints > "$O/joints.txt"
# As keel-k7 writes its crew down, but both hands as they lie round a thin stick (keel-eating's stick_grip), which does for a bar, a pole and a wheel too.
sed -e 's/^int main()/int crew_main_(Directory here)/' -e 's/if(let here=host_start_directory("write,create"))/if(who>=0)/' -e 's/List<Carved> f=w.at_pose(hanging());/Rig held_=rigged(b,hanging());Wish shut_=stick_grip(b,64).shut;held_.wishes.push(shut_);held_.wishes.push(shut_);lay_fingers(b,held_);List<Carved> f=w.at_rig(held_);/' $K/people/crew_down.cap > $T/build/crew/visitors_down.cap; grep -q stick_grip $T/build/crew/visitors_down.cap; cat "$H/floss_down.cap" >> $T/build/crew/visitors_down.cap
(cd $T; N=research/keel-eating; . $N/sources.sh; $C build --strict --release --root . -o "$O/down.c" $EATING build/crew/visitors_down.cap; cc -O2 -std=gnu11 -w -I$R/runtime "$O/down.c" -o "$O/down" -lm)
(cd "$O"; seq 0 7 | xargs -P4 -I{} sh -c './down {} $(sed -n "$(({}+1))p" joints.txt) > floss{}.txt'; mkdir -p build/people; mv crew?.csv build/people/)
python3 "$H/pack.py" table "$O" > $K/build/carnival/meals.cap; cp "$H/visitors.cap" $K/build/carnival/
L=$(cd $K && python3 -c 'import sources; print(" ".join("research/keel-k7/" + f for f in sources.PEOPLE + ["lib/people/made_from.cap"]))')
$C build --strict --release --root . -o $K/build/carnival/visitors.c $L $K/build/carnival/meals.cap $K/build/carnival/visitors.cap; cc -O2 -std=gnu11 -w -Iruntime $K/build/carnival/visitors.c -o "$O/visitors" -lm
cd "$O"; seq 0 7 | xargs -P4 -I{} sh -c './visitors {} > person{}.txt'
