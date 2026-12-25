set -e
F=/home/claude/saddle/research/keel-maps/field; cd /home/claude/w-furn; cp $F/bake.cap $F/bake_gaza.cap research/zz/; N=research/keel-furniture; . $N/sources.sh; G=$(grep -ln "Soup soup\|void slab(" research/zz/*.cap | head)
./build/capstanc build -o build/bg.c $FURNITURE research/zz/bake.cap research/zz/bake_gaza.cap && gcc -O2 -w -std=gnu11 -Iruntime build/bg.c -o build/bg -lm && python3 -I -S bin/capstan-launch build/bg > /tmp/gaza.txt; cut -c1-60 /tmp/gaza.txt
