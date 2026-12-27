set -e
F=/home/claude/saddle/research/keel-maps/field; cd /home/claude/w-furn; cp $F/bake.cap $F/bake_summer.cap research/zz/; N=research/keel-furniture; . $N/sources.sh; G=$(grep -ln "Soup soup\|void slab(" research/zz/*.cap | head)
./build/capstanc build -o build/bs.c $FURNITURE research/zz/bake.cap research/zz/bake_summer.cap && gcc -O2 -w -std=gnu11 -Iruntime build/bs.c -o build/bs -lm && python3 -I -S bin/capstan-launch build/bs > /tmp/summer.txt; cut -c1-60 /tmp/summer.txt
