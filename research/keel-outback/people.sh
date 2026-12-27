#!/bin/sh
# Compiles the program that makes the people, build/outback-people. They are Keel's shared people (research/keel-athletes and research/keel-hands), taken as they stand at the commit in people-from: that commit
# is laid out beside this tree in build/shared-people, and nothing of it is copied here. To take newer people, write the newer commit and its branch in people-from and run build.sh.
set -eu
cd "$(dirname "$0")/../.."; top=$PWD; G=research/keel-outback; S=build/shared-people; mkdir -p build
read -r commit branch < $G/people-from
git cat-file -e "$commit^{commit}" 2>/dev/null || git fetch -q origin "$branch"
[ -e $S/.git ] || { git worktree prune; git worktree add -q --detach $S "$commit"; }
[ "$(git -C $S rev-parse HEAD)" = "$commit" ] || git -C $S checkout -q --detach "$commit"
# Their way of moulding skin needs one thing of this tree's mesh.cap that theirs does not have yet, so ours stands in for it.
mkdir -p $S/build/outback; cp research/keel-live/bake.cap $G/people.cap $G/kit.cap research/keel-k7/lib/core/mesh.cap $S/build/outback/; cp ${MAIN:-$G/programs/people.cap} $S/build/outback/main.cap
cd $S; N=research/keel-athletes; . $N/sources.sh
# What the athletes' own pictures need and this does not (sports, running, scenes) is left out: the compiler takes a program of a certain size.
files=$(unarmed $(calm $(blind $(without "sports ready three moments scenes anyone likeness tape girths outline plays gait posing viewing cloth_moving"))))
files=$(echo "$files" | sed "s#research/keel-k7/lib/core/mesh.cap#build/outback/mesh.cap#")
"$top/build/capstanc" build -o "$top/build/outback-people.c" $files build/outback/bake.cap build/outback/people.cap build/outback/kit.cap build/outback/main.cap
cd "$top"; cc -O2 -w -std=gnu11 -Iruntime build/outback-people.c -o build/outback-people -lm
