set -e
cd /home/claude/w-arms2; F=/home/claude/saddle/research/keel-maps/field; mkdir -p build research/zz; cp /home/claude/saddle/build/capstanc* build/; cp $F/bake.cap $F/bake_arms.cap research/zz/; A=research/keel-arms; . $A/sources.sh
./build/capstanc build -o build/ba.c $ARMS research/zz/bake.cap research/zz/bake_arms.cap && gcc -O2 -w -std=gnu11 -Iruntime build/ba.c -o build/ba -lm
python3 -I -S bin/capstan-launch build/ba models > /tmp/arms2.txt; python3 -I -S bin/capstan-launch build/ba held > /tmp/arms_held2.cap
