#!/bin/sh
# Build Schooner's desktop for the board: a kernel (kernel/desktop_image.cap) with one program in it, which has the
# design, Shroud and kernel/helm/desktop.cap.
# Usage: desktop.sh CAPSTANC DESIGN ART DOTS OUTPUT [IMAGE [PROGRAM]]
#     DESIGN   examples/shroud/schooner, from the pull request that has the design with
#              Anchor, the menu and draw_part in it; lib/mate/helpers.cap is taken from the same place
#     ART      assets/branding/Aldis-Tableau.png, for the sample faces (needs Pillow with WebP, as the
#              photographs do)
#     DOTS     pixels to a point: 1, or 2 for a fine screen
#     IMAGE    the kernel, desktop_image if not said; the others are for tests/helm/desktop_quick.py
#     PROGRAM  the program in it, desktop_program if not said
set -eu
root=$(cd "$(dirname "$0")/../.." && pwd)
capstanc=$1 design=$2 art=$3 dots=$4 out=$5 image=${6:-desktop_image} program=${7:-desktop_program}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 -I "$design/pilot/web/faces.py" "$art" "$tmp/faces.rgb"
python3 -I - "$design" "$tmp" "$dots" <<'PY'
import base64, pathlib, sys
from PIL import Image
design, tmp = map(pathlib.Path, sys.argv[1:3])
fonts, things, dots = design / "fonts", design / "pilot/keepsakes", int(sys.argv[3])
parts = [fonts / (n + "-Latin.ttf") for n in ("Figtree-Medium", "Figtree-Bold", "Newsreader-Text")] + [tmp / "faces.rgb", fonts / "JetBrainsMono-Regular-Latin.ttf"]
parts = [p.read_bytes() for p in parts]
texts = [p.hex() for p in parts]
def small(b): return base64.b64encode(b).decode()
for n in range(3):
    y, b, r = Image.open(things / f"photo-{n}.webp").convert("RGB").resize((400 * dots, 250 * dots), Image.LANCZOS).convert("YCbCr").split()
    half = (200 * dots, 125 * dots)
    texts.append(small(y.tobytes() + b.resize(half, Image.BOX).tobytes() + r.resize(half, Image.BOX).tobytes()))
lines = ['    if (i == %d) { return "%s"; }' % (i, t) for i, t in enumerate(texts)]
(tmp / "built_in.cap").write_text("\n".join(["export string built_in_text(int i) {", *lines, '    return "";', "}", ""]))
PY
echo "export const int DOTS = $dots;" > "$tmp/dots.cap"
set -- lib/native/rt.cap lib/std/utf8.cap
for f in geom color path raster png ttf text theme view layout paint a11y ui; do set -- "$@" "lib/shroud/$f.cap"; done
set -- "$@" lib/std/text.cap "$design/../../../lib/mate/helpers.cap" "$tmp/dots.cap"
for f in quick kit things flags previews icons badges pilot/brush pilot/harbour pilot/desk pilot/papers pilot/menu pilot/screen pilot/home pilot/lockers pilot/programs pilot/talk \
    pilot/aldis pilot/anchor_rules pilot/anchor pilot/signals pilot/sheets pilot/host; do
    set -- "$@" "$design/$f.cap"
done
cd "$root"
"$capstanc" native --program --arm64 -o "$tmp/$program.cap" --rt "$@" "$tmp/built_in.cap" kernel/desktop_words.cap "kernel/$program.cap"
"$capstanc" native --kernel --arm64 -o "$out" --rt lib/native/rt.cap "$tmp/dots.cap" kernel/desktop_words.cap "kernel/$image.cap" "$tmp/$program.cap"
