cd /home/claude/saddle; M=research/keel-maps
./build/capstanc build -o build/gc.c lib/shroud/geom.cap lib/keel/coordinates.cap lib/keel/predicates.cap lib/keel/polygon.cap $M/ground.cap $M/forces.cap $M/game.cap $M/game_checks.cap 2>&1 | grep -v -i warning | head -40
cc -O2 -std=gnu11 -Iruntime build/gc.c -o build/gc.bin && ./build/gc.bin
