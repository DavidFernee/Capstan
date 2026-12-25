#!/bin/sh
# Dresses, faces and bakes every man in the game again from the newest work on people, for when those branches have moved on.
#   people.sh WORK ARMS.cap OUT [UNIFORMS] [PEOPLE] [HANDS] [KIND...]
# WORK: a folder of its own for the two checkouts. ARMS.cap: what bake_arms.cap wrote. OUT: where the baked text goes, for packs.sh.
# UNIFORMS and PEOPLE: what to check out; as they stand, #1284 has the newest research/keel-cloth, #1331 research/keel-athletes and #1312 research/keel-hands.
# KIND: only these (heads, hands, or a name bake_men.cap knows); all of them otherwise, which takes about twenty minutes on two processors.
set -eu
F=$(cd "$(dirname "$0")" && pwd); W=$1; A=$2; O=$3; U=${4:-refs/pull/1284/head}; P=${5:-refs/pull/1331/head}; H=${6:-refs/pull/1312/head}; [ $# -le 6 ] && shift $# || shift 6
KINDS=${*:-heads hands guard ours mine afoot crew camp cairo romani gaza summer ward theirs}
mkdir -p "$W" "$O"; W=$(cd "$W" && pwd); O=$(cd "$O" && pwd)
checked_out() { git -C "$F" fetch -q origin "$2"; C=$(git -C "$F" rev-parse FETCH_HEAD); if [ -d "$W/$1" ]; then git -C "$W/$1" checkout -q --detach "$C"; else git -C "$F" worktree add -q --detach "$W/$1" "$C"; fi; echo "$1 $C"; mkdir -p "$W/$1/build/zz"; }
checked_out people "$P"; checked_out uniforms "$U"; checked_out hands "$H"
# Each branch is built by the compiler that goes with it.
for d in people uniforms; do make -s -C "$W/$d" build/capstanc; done
[ -e "$W/hands/build/capstanc" ] || { cp "$W/people/build/capstanc" "$W/people/build/capstanc.bin" "$W/hands/build/"; }      # #1312 stands on an older base; the newer compiler takes it
cd "$W/hands"; N=research/keel-hands; . "$N/sources.sh"; cp "$F/bake_fine.cap" "$F/bake_hands.cap" build/zz/
./build/capstanc build -o build/hands.c $SEEN research/keel-athletes/lib/felt.cap build/zz/bake_fine.cap build/zz/bake_hands.cap; cc -O3 -w -std=gnu11 -Iruntime build/hands.c -o build/hands -lm
cd "$W/people"; N=research/keel-athletes; . "$N/sources.sh"; cp "$F/bake_fine.cap" "$F/bake_heads.cap" build/zz/
./build/capstanc build -o build/heads.c $PHOTO build/zz/bake_fine.cap build/zz/bake_heads.cap; cc -O3 -w -std=gnu11 -Iruntime build/heads.c -o build/heads -lm
cd "$W/uniforms"; N=research/keel-cloth; . "$N/sources.sh"; cp "$F/bake.cap" "$F/bake_sewn.cap" "$F/bake_men.cap" build/zz/; cp "$A" build/zz/arms_held.cap
for f in draw outfit; do python3 "$F/men.py" "$N/lib/$f.cap" "build/zz/$f.cap"; done
L=$(echo $DRAWING | sed "s#$N/lib/draw.cap#build/zz/draw.cap#;s#$N/lib/outfit.cap#build/zz/outfit.cap#")
./build/capstanc build -o build/men.c $L build/zz/arms_held.cap build/zz/bake.cap build/zz/bake_sewn.cap build/zz/bake_men.cap; cc -O3 -w -std=gnu11 -Iruntime build/men.c -o build/men -lm
for k in $KINDS; do if [ "$k" = heads ]; then for i in 0 1 2 3 4 5 6 7 8 9 26 27 30; do echo "head $i"; done; elif [ "$k" = hands ]; then for i in 0 1 2; do for s in 0 1; do echo "hand $i $s"; done; done; else echo "man $k"; fi; done > "$W/jobs"
export W O; xargs -P "$(nproc)" -L 1 sh -c 'if [ "$0" = head ]; then cd "$W/people"; python3 -I -S bin/capstan-launch build/heads "$1" > "$O/head-$1.txt"; elif [ "$0" = hand ]; then cd "$W/hands"; python3 -I -S bin/capstan-launch build/hands "$1" "$2" > "$O/hand-$1-$2.txt"; else cd "$W/uniforms"; python3 -I -S bin/capstan-launch build/men "$1" > "$O/men-$1.txt"; fi' < "$W/jobs"
