set -e
cd /home/claude/w-uni; F=/home/claude/saddle/research/keel-maps/field; cp $F/bake.cap $F/bake_sewn.cap $F/bake_men.cap research/zz/; cp /tmp/arms_held.cap research/zz/
N=research/keel-cloth; . $N/sources.sh
python3 $F/men.py $N/lib/draw.cap research/zz/draw.cap; python3 $F/men.py $N/lib/outfit.cap research/zz/outfit.cap
L=$(echo $DRAWING | sed "s#$N/lib/draw.cap#research/zz/draw.cap#;s#$N/lib/outfit.cap#research/zz/outfit.cap#")
./build/capstanc build -o build/bm.c $L research/zz/arms_held.cap research/zz/bake.cap research/zz/bake_sewn.cap research/zz/bake_men.cap 2>&1 | grep -A3 "error" | head -40 || true
gcc -O3 -march=native -w -std=gnu11 -Iruntime build/bm.c -o build/bm -lm
