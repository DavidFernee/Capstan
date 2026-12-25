set -e
F=/home/claude/saddle/research/keel-maps/field; cd /home/claude/w-furn; cp $F/bake.cap $F/bake_rafa.cap research/zz/; N=research/keel-furniture; . $N/sources.sh; G=$(grep -ln "Soup soup\|void slab(" research/zz/*.cap | head)
./build/capstanc build -o build/br.c $FURNITURE research/zz/bake.cap research/zz/bake_rafa.cap && gcc -O2 -w -std=gnu11 -Iruntime build/br.c -o build/br -lm && python3 -I -S bin/capstan-launch build/br > /tmp/rafa.txt; cut -c1-60 /tmp/rafa.txt
