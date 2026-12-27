#!/bin/sh
# The pack `street` with the road vehicles of research/keel-twin (#1344), for a tree that has them; this folder alone draws plainer ones. Run after
# build_game.sh, which it finishes: build/street.k7, build/light/street.k7 and build/streetopen.k7 (the same without Bolte Bridge, for *Victory*) are written again. Another place to find it: TWIN=...
set -eu
cd "$(dirname "$0")/../../.."; K=research/keel-k7; T=${TWIN:-research/keel-twin}; test -f $T/road/working.cap || { echo "no road vehicles at $T"; exit 1; }
F=$K/build/driven; mkdir -p $F
fit(){ sed -E 's/\b(ALLOY|FINE|hoop)\b/twin_\1/g;s/\bcorner_\(/twin_corner_(/g' > $F/$1; }        # names that this folder has too
# Copies of their files that need none of their renderer, on coarser nets: the same curves and the same cuts, with fewer stations between.
{ grep -E "^export const int (EDGE|TYRE|ENAMEL|FLAKE|WINDOW_GLASS|LENS|PIANO|TRIM|ALLOY|LAMP_PLASTIC|ROAD_TYRE|UPHOLSTERY|LOOKING_GLASS)=" $T/lib/render/coats.cap; grep -oE "export const int ARMOUR=[0-9]+;" $T/lib/render/coats.cap; } | fit coats.cap
{ sed -n '/^export List<int> nums(/,/^int tiny_/p' $T/lib/yard/loft.cap; grep "^export int lock_inner" $T/lib/land/duty.cap; } | fit curve.cap
sed -E '/^export Scene\? fair_scene/d;/^        int base=a.col.len/d;/a.lo=p3\(m_min\(a.lo.x/d;/^export void tipped/d;s/FLANK=22;/FLANK=9;/;s/GLAZED=9;/GLAZED=2;/;s/BENT=8;/BENT=3;/;s/ACROSS=14;/ACROSS=3;/;s/END_WIDE=28;/END_WIDE=14;/;s/ROUND_ALL=54;/ROUND_ALL=18;/;s/int m=5;for\(int j=0;j<=m/int m=2;for(int j=0;j<=m/;s/int n=10;for\(int i=0;i<n;i\+=1\)\{int x=a/int n=4;for(int i=0;i<n;i+=1){int x=a/' $T/lib/land/coachwork.cap | fit coachwork.cap
sed -E '/List<Spin> opened\(/d;s/FRONT_ROWS=38;/FRONT_ROWS=14;/;s/circle\(x,y,r,44\)/circle(x,y,r,18)/;s/circle\(x,y,r\+lip,44\)/circle(x,y,r+lip,18)/g;s/int n=36;for/int n=14;for/;s/c\.skin\(step\)/c.skin(step*3)/;s/\/22,1\)/\/130,1)/' $T/lib/land/motorcar.cap | fit motorcar.cap
sed -E 's/int n=64;for/int n=0;for/;s/int bands=4;/int bands=1;/;s/,48,true\)/,16,true)/' $T/lib/land/wheels.cap | fit wheels.cap
sed -E 's/^(export void turned_z\(.*int sides\)\{)/\1sides=m_min(sides,18);/' $T/lib/land/running.cap | fit running.cap
sed -E 's/^(export void cushion\(.*int fine\)\{)/\1fine=8;/' $T/lib/land/cabin.cap | fit cabin.cap
sed 's/^export struct Built/export struct Footing { int half; }\nexport struct Built/' $T/road/cars.cap | fit cars.cap
fit fleet.cap < $T/road/fleet.cap; fit shapes.cap < $T/road/shapes.cap; fit working.cap < $T/road/working.cap; for n in real quantity evidence; do cp $T/lib/science/$n.cap $F/; done
L=""; for n in real quantity evidence coats curve running coachwork wheels cabin motorcar fleet shapes cars working; do L="$L $F/$n.cap"; done
build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o $K/build/driver $(cd $K; python3 sources.py street) $L $K/capstan/twin_vehicles.cap; chmod 700 $K/build/driver
$K/build/driver full > $F/street.k7; $K/build/driver open > $F/open.k7; $K/build/driver light > $F/light.k7; mv $F/street.k7 $K/build/street.k7; mv $F/open.k7 $K/build/streetopen.k7; mv $F/light.k7 $K/build/light/street.k7
