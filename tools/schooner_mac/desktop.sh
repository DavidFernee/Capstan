#!/bin/sh
# Build Schooner's desktop as a kernel for the board: the design, Shroud, kernel/helm/desktop.cap and desktop_kernel.cap.
# Usage: desktop.sh CAPSTANC DESIGN ART DOTS OUTPUT
#     DESIGN   examples/shroud/schooner, from the pull request that has the design
#     ART      assets/branding/Aldis-Tableau.png, for the sample faces (needs Pillow)
#     DOTS     pixels to a point: 1, or 2 for a fine screen
set -eu
root=$(cd "$(dirname "$0")/../.." && pwd)
capstanc=$1 design=$2 art=$3 dots=$4 out=$5
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 -I "$design/pilot/web/faces.py" "$art" "$tmp/faces.rgb"
python3 -I - "$design/fonts" "$tmp" <<'PY'
import pathlib, sys
fonts, tmp = map(pathlib.Path, sys.argv[1:])
parts = [fonts / (n + "-Latin.ttf") for n in ("Figtree-Medium", "Figtree-Bold", "Newsreader-Text")] + [tmp / "faces.rgb"]
lines = ['    if (i == %d) { return "%s"; }' % (i, p.read_bytes().hex()) for i, p in enumerate(parts)]
(tmp / "built_in.cap").write_text("\n".join(["export string built_in_hex(int i) {", *lines, '    return "";', "}", ""]))
PY
echo "export const int DOTS = $dots;" > "$tmp/dots.cap"
set -- lib/native/rt.cap lib/std/utf8.cap
for f in geom color path raster png ttf text theme view layout paint a11y ui; do set -- "$@" "lib/shroud/$f.cap"; done
set -- "$@" "$tmp/dots.cap"
for f in kit things flags previews pilot/brush pilot/harbour pilot/desk pilot/screen pilot/home pilot/lockers pilot/programs pilot/talk pilot/aldis pilot/sheets pilot/host; do
    set -- "$@" "$design/$f.cap"
done
cd "$root"
"$capstanc" native --kernel --arm64 -o "$out" --rt "$@" "$tmp/built_in.cap" kernel/helm/machine.cap kernel/helm/desktop.cap kernel/helm/desktop_kernel.cap
