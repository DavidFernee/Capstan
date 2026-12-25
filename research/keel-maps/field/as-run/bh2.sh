set -e
cd /home/claude/w-tack2; F=/home/claude/saddle/research/keel-maps/field; mkdir -p research/zz; cp $F/bake.cap $F/bake_horses.cap research/zz/
T=research/keel-tack; . $T/sources.sh
./build/capstanc build -o build/bh.c $TACK research/zz/bake.cap research/zz/bake_horses.cap
gcc -O2 -w -std=gnu11 -Iruntime build/bh.c -o build/bh -lm
