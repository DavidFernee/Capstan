set -e
cd /home/claude/w-ath; cp /home/claude/saddle/research/keel-maps/field/bake_fine.cap /home/claude/saddle/research/keel-maps/field/bake_heads.cap research/zz/; N=research/keel-athletes; . $N/sources.sh
./build/capstanc build -o build/bh.c $PHOTO research/zz/bake_fine.cap research/zz/bake_heads.cap 2>&1 | grep -A2 "error" | head -30 || true
gcc -O3 -march=native -w -std=gnu11 -Iruntime build/bh.c -o build/bh -lm
