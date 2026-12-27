set -e
F=/home/claude/saddle/research/keel-maps/field; cd /home/claude/w-furn; cp $F/bake.cap $F/bake_plane.cap research/zz/; N=research/keel-furniture; . $N/sources.sh; G=$(grep -ln "Soup soup\|void slab(" research/zz/*.cap | head)
./build/capstanc build -o build/bp.c $FURNITURE research/zz/bake.cap research/zz/bake_plane.cap && gcc -O2 -w -std=gnu11 -Iruntime build/bp.c -o build/bp -lm && python3 -I -S bin/capstan-launch build/bp > /tmp/plane.txt; cut -c1-60 /tmp/plane.txt
