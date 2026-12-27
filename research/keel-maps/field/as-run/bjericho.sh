set -e
F=/home/claude/saddle/research/keel-maps/field; cd /home/claude/w-furn; cp $F/bake.cap $F/bake_jericho.cap research/zz/; N=research/keel-furniture; . $N/sources.sh; G=$(grep -ln "Soup soup\|void slab(" research/zz/*.cap | head)
./build/capstanc build -o build/bk.c $FURNITURE research/zz/bake.cap research/zz/bake_jericho.cap && gcc -O2 -w -std=gnu11 -Iruntime build/bk.c -o build/bk -lm && python3 -I -S bin/capstan-launch build/bk > /tmp/jericho.txt; cut -c1-60 /tmp/jericho.txt
