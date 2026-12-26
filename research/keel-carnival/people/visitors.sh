#!/bin/sh
# People for the fairground, from Keel's shared libraries: bodies and faces (keel-athletes, keel-visage), hands (keel-hands), eating (keel-eating), and keel-k7's way of writing a person down.
#   people/visitors.sh TREE OUT_FOLDER       TREE has research/keel-eating (#1400) with the newest people (#1367) and their walk (#1380) merged into it. Some fifteen minutes on four cores. Then web/bake.sh OUT_FOLDER.
# Nothing of theirs is copied here: when those libraries change, run this again.
set -eu
H=$(cd "$(dirname "$0")" && pwd); T=$(cd "$1" && pwd); mkdir -p "$2"; O=$(cd "$2" && pwd); cd "$H/../../.."; R=$PWD; K=research/keel-k7; C=$R/build/capstanc; mkdir -p $K/build/carnival $T/build/crew
$C build --strict --release --root . -o $K/build/joints.c $(python3 $K/sources.py joints); cc -O2 -std=gnu11 -w -Iruntime $K/build/joints.c -o $K/build/joints -lm; $K/build/joints > "$O/joints.txt"
# As keel-k7 writes its crew down, but each with a face, skin, hair and eyes that Keel's people have chosen together, and both hands as they lie round a thin stick (keel-eating's stick_grip), which does for a bar, a pole and a wheel too.
sed -e 's/^int main()/int crew_main_(Directory here)/' -e 's/if(let here=host_start_directory("write,create"))/if(who>=0)/' -e 's/Athlete a=hand_of(who);/Athlete a=visitor_of(who,p);/' -e 's/Borne w=borne_of(a,p)/MovingPerson w=moving_person(a,p)/' -e 's/List<Carved> f=w.at_pose(hanging());/Rig held_=rigged(b,hanging());Wish shut_=stick_grip(b,64).shut;held_.wishes.push(shut_);held_.wishes.push(shut_);lay_fingers(b,held_);List<Carved> f=w.at_rig(held_);/' $K/people/crew_down.cap > $T/build/crew/visitors_down.cap; grep -q stick_grip $T/build/crew/visitors_down.cap; grep -q 'a=visitor_of(who,p)' $T/build/crew/visitors_down.cap; cat "$H/floss_down.cap" >> $T/build/crew/visitors_down.cap
# The people, their movements and one meal. Two names of keel-eating's are also keel-athletes' own, so it is built from copies in which they differ.
(cd $T; N=research/keel-eating; . $N/sources.sh; W="$(without "tape outline likeness feeling sports scenes three touch") $(leaving "penned guided spoon dinner sip" "$MEALS") research/keel-athletes/lib/footwork.cap"
M=""; for f in $W; do case "$f" in research/keel-eating/lib/*) n=build/crew/$(basename "$f"); sed -e 's/\bshare_\b/arm_share_/g' -e 's/\bkey_\b/meal_key_/g' "$f" > "$n"; M="$M $n";; *) M="$M $f";; esac; done
$C build --strict --release --root . -o "$O/down.c" $M build/crew/visitors_down.cap; cc -O2 -std=gnu11 -w -I$R/runtime "$O/down.c" -o "$O/down" -lm)
(cd "$O"; seq 0 7 | xargs -P3 -I{} sh -c './down {} $(sed -n "$(({}+1))p" joints.txt) > floss{}.txt'; mkdir -p build/people; mv crew?.csv build/people/)
python3 "$H/pack.py" table "$O" > $K/build/carnival/meals.cap; cp "$H/visitors.cap" $K/build/carnival/
# keel-k7 draws at most 400,000 triangles of anybody aboard; here all of a head of long hair is wanted, and web/people.py makes few of them afterwards.
sed 's/MAX_TRI=400000/MAX_TRI=1500000/' $K/lib/core/mesh.cap > $K/build/carnival/mesh.cap; grep -q MAX_TRI=1500000 $K/build/carnival/mesh.cap
L=$(cd $K && python3 -c 'import sources; print(" ".join("research/keel-k7/" + f for f in sources.PEOPLE + ["lib/people/made_from.cap"]).replace("research/keel-k7/lib/core/mesh.cap", "research/keel-k7/build/carnival/mesh.cap"))')
$C build --strict --release --root . -o $K/build/carnival/visitors.c $L $K/build/carnival/meals.cap $K/build/carnival/visitors.cap; cc -O2 -std=gnu11 -w -Iruntime $K/build/carnival/visitors.c -o "$O/visitors" -lm
cd "$O"; seq 0 7 | xargs -P4 -I{} sh -c './visitors {} > person{}.txt'
