#!/bin/sh
# Her first forty seconds as film, for the page to play from the moment she is told to let go until she herself is there: build/web/reel/w0-4.mp4 lying,
# t0-4.mp4 standing, eight seconds each. Every model must be packed first (build/*.k7). About forty minutes without a graphics card. Usage: reel.sh [w|t]
set -e; cd "$(dirname "$0")/.."; mkdir -p build/web/reel; cc -O1 -std=gnu11 -w -Iweb/shim -Ibuild -o build/opening tests/opening.c host/k7_core.c host/k7_admit.c -lEGL -lGLESv2 -lm
for s in ${1:-w t}; do [ $s = w ] && z="1144 520" || z="624 960"; set -- $z
for k in 0 1 2 3 4; do AA=4 K7_PART=$k/5 EGL_PLATFORM=surfaceless build/opening $1 $2 40 30 5 | ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s $1x$2 -r 30 -i - \
  -vf scale=out_color_matrix=bt709:out_range=tv -c:v libx264 -profile:v high -preset slow -crf 25 -maxrate 1600k -bufsize 2400k -bf 2 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart build/web/reel/$s$k.mp4; done; done
