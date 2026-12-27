set -e
F=/home/claude/saddle/research/keel-maps/field; cd /home/claude/w-furn; mkdir -p build research/zz; cp /home/claude/saddle/build/capstanc* build/; cp /home/claude/saddle/lib/shroud/png.cap lib/shroud/png.cap; cp $F/bake.cap $F/bake_cairo.cap research/zz/; N=research/keel-furniture; . $N/sources.sh
./build/capstanc build -o build/bca.c $FURNITURE research/zz/bake.cap research/zz/bake_cairo.cap && gcc -O2 -w -std=gnu11 -Iruntime build/bca.c -o build/bca -lm && python3 -I -S bin/capstan-launch build/bca > /tmp/cairo.txt; cut -c1-70 /tmp/cairo.txt; ls -la /tmp/cairo.txt
