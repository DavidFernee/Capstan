#!/bin/bash
# Makes the film of Melbourne's railway: ten shots, 1280 x 720, thirty frames a second. About an hour and a half on two cores.
#      build programs/reel.cap to build/reel (see check.sh), then:   bash film.sh OUT_FOLDER
# Needs a C compiler, ffmpeg, and Python with Pillow. Pictures already made are kept, so it can be stopped and begun again.
set -e
here=$(cd "$(dirname "$0")" && pwd); out=$(mkdir -p "$1" && cd "$1" && pwd); W=1280
gcc -O3 -march=native -ffast-math -o "$out/reel_frames" "$here/programs/reel.c" -lm
# One picture, its two halves at once: kNN is what is seen and dNN how far off it is.
picture(){ local o="$out/$1" K; K=$(printf %02d "$2"); [ -s "$o/d$K.ppm" ] && return; mkdir -p "$o/w0" "$o/w1"
  for h in 0 1; do (cd "$o/w$h" && "$here/build/reel" "$1" "$2" "$3" $h 2 $W > log) & done; wait
  python3 - "$o" "$K" <<'P'
import sys
from PIL import Image
o,K=sys.argv[1:]
for c,n in(('a','k'),('d','d')):
    a,b=[Image.open(f'{o}/w{h}/{c}{h}.png').convert('RGB') for h in(0,1)]
    m=Image.new('RGB',(a.width,a.height+b.height));m.paste(a,(0,0));m.paste(b,(0,a.height));m.save(f'{o}/{n}{K}.ppm')
P
}
# shot: how many pictures, and rays for each spot
i=0; for s in "4 6" "4 6" "4 6" "9 6" "4 9" "5 6" "4 10" "4 9" "4 6" "4 9"; do set -- $s; for ((k=0;k<$1;k++)); do picture $i $k $2; done
  "$here/build/reel" $i 0 1 2 2 $W > "$out/$i/table"; read -r w h n a _ < "$out/$i/table"; "$out/reel_frames" "$out/$i/table" "$out/$i" 0 $(((n-1)*a+1)) |
  ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s ${w}x$h -r 30 -i - -c:v libx264 -crf 16 -pix_fmt yuv420p "$out/shot$i.mp4"; i=$((i+1)); done
