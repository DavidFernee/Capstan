#!/bin/bash
# Makes the page of a man and a woman swimming in a pool, and of another two in the sea at Whitehaven Beach.      make.sh OUT      from the top of the repository, with build/capstanc built
# About an hour on four cores, most of it the sea. The sound needs keel-physics' programs/plash_sound (#1358) and ffmpeg; without them the page is made with none, and says so when it is asked for.
set -e; OUT=$(mkdir -p "${1:?where to}"; cd "$1"; pwd); POOL="22 17"; SEAS="36 31"; TOP=$PWD; N=research/keel-athletes; WORK=$(mktemp -d)
B=$(N=research/keel-beach; . $N/sources.sh; echo $SEA); . $N/sources.sh; L=$N/lib; P=$N/swimming; PLACE=$TOP/research/keel-beach/places
D="$(hairless "touch feeling crowd gait outline three sports likeness tape scenes plays moments girths ready anyone oval") $L/no_grass.cap $POSSIBLE $N/training/frame.cap $N/training/able.cap $SWIMMING $L/sender.cap"
make_() { o=$1; shift; if [ "$o" = skin ]; then set -- $(python3 -I $N/whittle.py $N/build/whittled/page_$o "$@"); fi; build/capstanc build --root . -o "$WORK/$o.c" "$@"; cc -O2 -w -Iruntime -o "$WORK/$o" "$WORK/$o.c" -lm -lpthread; }
make_ clips $D $P/lib/told.cap $P/programs/page_clips.cap &
make_ muscles $SKILLED $L/brawn.cap $SWIMMING $P/lib/efforts.cap $P/lib/mapped.cap $P/programs/page_muscles.cap &
make_ sea $D $P/lib/told.cap $B $P/lib/shore.cap $P/lib/open_water.cap $P/programs/page_sea.cap &
make_ land $B lib/shroud/geom.cap lib/shroud/path.cap lib/shroud/raster.cap lib/shroud/color.cap lib/shroud/png.cap $P/lib/shore.cap $P/programs/page_land.cap &
make_ heard $SKILLED $POSSIBLE $SWIMMING $B $P/lib/shore.cap $P/lib/open_water.cap $P/programs/heard.cap & wait
make_ skin $(boatless $(without "touch feeling crowd gait outline three sports likeness tape scenes plays oval playing moments girths ready holding")) $L/no_grass.cap $N/training/frame.cap $N/training/able.cap $(printf '%s\n' $STROKES | grep -v "splash\|wake\|swum") $P/lib/dressed.cap $L/sender.cap $L/skins.cap $P/lib/mapped.cap $P/programs/page_skin.cap
HEAR=; K=research/keel-physics; if [ -f $K/programs/plash_sound.cap ]; then HEAR=1; make_ sound $(N=$K; . $K/sources.sh; echo $T/science/real.cap $PLASH $K/lib/orchestra/player.cap $K/lib/orchestra/hall.cap $(ls $K/lib/orchestra/echo.cap 2>/dev/null || true)) $K/programs/plash_sound.cap; else echo "no sound: keel-physics' programs/plash_sound is not here"; fi
cp "$PLACE/whitehaven.place" "$WORK"; (cd "$WORK"; ./land); cd "$PLACE"; {
for w in $SEAS; do echo "$WORK/skin $w 2000 340 100 1 > $WORK/s$w.kns"; echo "$WORK/muscles $w 800 > $WORK/m$w.txt"; echo "$WORK/sea $w 0 > $WORK/c$w-3.ksw"; echo "$WORK/sea $w 1 > $WORK/w$w.bin"; done
for w in $POOL; do echo "$WORK/skin $w 2000 340 100 0 > $WORK/s$w.kns"; echo "$WORK/muscles $w 1000 > $WORK/m$w.txt"; for c in 0 1 2; do echo "$WORK/clips $w $c > $WORK/c$w-$c.ksw"; done; done; } | tr '\n' '\0' | xargs -0 -P4 -n1 sh -c
if [ -n "$HEAR" ]; then hear() { "$WORK/heard" $1 $2 > "$WORK/$1-$2.rows"; tail -n +2 "$WORK/$1-$2.rows" > "$WORK/$1-$2.txt"; python3 -I -S "$TOP/bin/capstan-launch" "$WORK/sound" "$WORK/$1-$2.txt" $3 > "$WORK/$1-$2.out"; python3 -I "$TOP/$P/web/sound.py" "$WORK/$1-$2.rows" "$WORK/$1-$2.out" "$OUT/a$1-$2.mp3"; }
for w in $POOL; do for c in 0 1 2; do hear $w $c pool & done; done; for w in $SEAS; do hear $w 3 & done; wait; fi
cd "$TOP"; python3 -I $P/web/pack.py "$WORK" "$OUT" $POOL sea $SEAS; cp $P/web/index.html $P/web/page.js "$OUT"; rm -r "$WORK"
