cd /home/claude/saddle; T=research/keel-tack; . $T/sources.sh; M=research/keel-maps
./build/capstanc build -o build/menu.c $TACK $M/relics.cap $M/capitals.cap $M/menu.cap 2>&1 | grep -A3 error; gcc -O3 -march=native -w -std=gnu11 -Iruntime build/menu.c -o build/menu-bin -lm; cd /tmp/mn; python3 -I -S /home/claude/saddle/bin/capstan-launch /home/claude/saddle/build/menu-bin $1 $2 $3 1
