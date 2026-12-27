set -e
F=/home/claude/saddle/research/keel-maps/field; cd /home/claude/w-furn; mkdir -p build research/zz; cp /home/claude/saddle/build/capstanc* build/; cp $F/bake.cap $F/bake_wells.cap research/zz/; N=research/keel-furniture; . $N/sources.sh
sed "s/^export void furnish_for.*$//" $N/lib/suites.cap > research/zz/suites.cap
./build/capstanc build -o build/bw.c $FURNITURE research/zz/suites.cap research/zz/bake.cap research/zz/bake_wells.cap && gcc -O2 -w -std=gnu11 -Iruntime build/bw.c -o build/bw -lm && python3 -I -S bin/capstan-launch build/bw > /tmp/wells.txt; cut -c1-60 /tmp/wells.txt
