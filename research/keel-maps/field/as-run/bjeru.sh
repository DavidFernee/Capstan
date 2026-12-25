set -e
F=/home/claude/saddle/research/keel-maps/field; cd /home/claude/w-furn; cp $F/bake.cap $F/bake_jerusalem.cap research/zz/; N=research/keel-furniture; . $N/sources.sh; G=$(grep -ln "Soup soup\|void slab(" research/zz/*.cap | head)
./build/capstanc build -o build/bj.c $FURNITURE research/zz/bake.cap research/zz/bake_jerusalem.cap && gcc -O2 -w -std=gnu11 -Iruntime build/bj.c -o build/bj -lm && python3 -I -S bin/capstan-launch build/bj > /tmp/jeru.txt; cut -c1-60 /tmp/jeru.txt
