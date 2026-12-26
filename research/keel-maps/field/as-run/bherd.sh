set -e
cd /home/claude/w-life; F=/home/claude/saddle/research/keel-maps/field; cp $F/bake.cap $F/bake_herd.cap $F/bake_horses.cap research/zz/
sed -i 's/\beased_(/eased_tack(/g' research/keel-tack/lib/saddle.cap   # animal/life has an eased_ too
T=research/keel-tack; . $T/sources.sh
for p in herd horses; do ./build/capstanc build -o build/b$p.c $TACK research/zz/bake.cap research/zz/bake_$p.cap > /tmp/b.log 2>&1 || { grep -A3 "error" /tmp/b.log | head -20; exit 1; }; gcc -O2 -w -std=gnu11 -Iruntime build/b$p.c -o build/b$p -lm; done
