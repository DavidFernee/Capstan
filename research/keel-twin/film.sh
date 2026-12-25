#!/bin/bash
# Makes the film of Melbourne's railway: ten shots, 1280 x 720, thirty frames a second. About an hour and a half on two cores.
#      build programs/reel.cap to build/reel (see check.sh), then:   bash film.sh OUT_FOLDER
# Needs a C compiler, ffmpeg, and Python with Pillow. Pictures already made are kept, so it can be stopped and begun again.
set -e
here=$(cd "$(dirname "$0")" && pwd); out=$(mkdir -p "$1" && cd "$1" && pwd); W=1280
gcc -O3 -march=native -ffast-math -o "$out/reel_frames" "$here/programs/reel.c" -lm
python3 "$here/programs/film_titles.py" "$out"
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
  "$here/build/reel" $i 0 1 2 2 $W > "$out/$i/table"; read -r w h n a _ < "$out/$i/table"; n=$(((n-1)*a+1)); L=$(python3 -c "print($n/30)"); cap=cap$i.png
  f="[1]format=rgba,fade=in:st=0.3:d=0.5:alpha=1,fade=out:st=3.3:d=0.5:alpha=1[c];[0][c]overlay=format=auto:shortest=1"; [ $i = 0 ] && f="$f,fade=in:st=0:d=0.8"
  if [ $i = 9 ]; then cap=end.png; f="[0]tpad=stop_mode=clone:stop_duration=3[v];[1]format=rgba,fade=in:st=$(python3 -c "print($L-1.6)"):d=1:alpha=1[c];[v][c]overlay=format=auto:shortest=1,fade=out:st=$(python3 -c "print($L+2.1)"):d=0.8"; fi
  "$out/reel_frames" "$out/$i/table" "$out/$i" 0 $n | ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s ${w}x$h -r 30 -i - -loop 1 -framerate 30 -t 12 -i "$out/$cap" -filter_complex "$f" -an -c:v libx264 -crf 17 -pix_fmt yuv420p -r 30 "$out/shot$i.mp4"; i=$((i+1)); done
for ((k=0;k<10;k++)); do echo "file shot$k.mp4"; done > "$out/list.txt"; ffmpeg -v error -y -f concat -safe 0 -i "$out/list.txt" -c copy -movflags +faststart "$out/film.mp4"
