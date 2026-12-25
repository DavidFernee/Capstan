F=/home/claude/saddle/research/keel-maps/field
( cd /home/claude/w-depot; mkdir -p research/zz; cp $F/bake.cap $F/bake_camp.cap research/zz/; N=research/keel-twin; . $N/sources.sh; ./build/capstanc build -o build/bc.c $HORSES research/zz/bake.cap research/zz/bake_camp.cap && gcc -O2 -w -std=gnu11 -Iruntime build/bc.c -o build/bc -lm && python3 -I -S bin/capstan-launch build/bc > /tmp/camp.txt )
