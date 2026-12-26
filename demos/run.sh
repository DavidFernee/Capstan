#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
demo=${1:-}
mode=${2:-check}
case "$mode" in check|open|web|film) ;; *) echo 'Expected check, open, web or film' >&2; exit 2;; esac
libs=(lib/shroud/*.cap)
case "$demo" in
  windward) file=windward.cap ;;
  horizon) file=Horizon.cap; libs+=(lib/keel/mesh.cap) ;;
  last-light) file=LastLight.cap; libs+=(lib/keel/mesh.cap) ;;
  purser) file=Purser.cap ;;
  aldis) file=Aldis.cap ;;
  chartroom) file=Chartroom.cap ;;
  last-albatross) file=Film.cap; libs=() ;;
  *) echo 'Choose windward, horizon, last-light, aldis, chartroom, purser or last-albatross' >&2; exit 2 ;;
esac
case "$demo:$mode" in
  *:check|windward:web|horizon:web|aldis:web|chartroom:web|last-light:web|last-albatross:film) ;;
  last-albatross:open|*:web|*:film) echo 'Unsupported mode for this demo' >&2; exit 2 ;;
esac
out="build/demos/$demo"
mkdir -p "$out/raw"
bin/capstan build --strict "${libs[@]}" "demos/$demo/$file" -o "$out/app"
case "$demo" in
 last-albatross)
    bin/capstan-launch "$out/app" > "$out/frames"
    test "$(wc -l < "$out/frames")" -eq 2160
    if [[ $mode == film ]]; then
      cp demos/last-albatross/* "$out/"
      (cd "$out"; python3 studio.py; python3 ambient.py; bash finish.sh)
    fi
    echo "Film output in $out"
    exit 0 ;;
 purser)
    cp lib/shroud/fonts/*.ttf "$out/"
    (
      cd "$out"
      if [[ $mode == open ]]; then
        ../../../bin/capstan-launch ./app
      else
        checks=$(mktemp -d ./checks-XXXXXXXX)
        ../../../bin/capstan-launch ./app "$checks"
        echo "Test journal, CSV exports and PNGs in $out/$checks"
      fi
    )
    exit 0 ;;
 aldis|chartroom)
    cp lib/shroud/fonts/*.ttf "$out/"
    if [[ $demo == aldis ]]; then
      convert assets/branding/Aldis-Tableau.png -depth 8 rgb:"$out/tableau.rgb"
    else
      python3 demos/chartroom/prepare.py "$out"
    fi
    if [[ $mode == open ]]; then (cd "$out"; ../../../bin/capstan-launch ./app); exit 0; fi
    (cd "$out"; ../../../bin/capstan-launch ./app raw > routes)
    tail -1 "$out/routes" ;;
 *)
    if [[ $mode == open ]]; then bin/capstan-launch "$out/app"; exit 0; fi
    bin/capstan-launch "$out/app" "$out/raw" ;;
esac
if [[ $mode == web ]]; then
  cp demos/"$demo"/* "$out/"
  case "$demo" in
    windward|horizon) python3 demos/rig_viewer.py "$out" ;;
    aldis) (cd "$out"; python3 pack.py) ;;
    chartroom) (cd "$out"; python3 bundle.py; node test.js) ;;
    last-light) (cd "$out"; python3 pack.py; python3 verify.py) ;;
  esac
fi
echo "Output in $out"
