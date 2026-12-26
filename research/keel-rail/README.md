# Flinders Street to Hawthorn

A train simulator that runs in a browser. The player drives a six-car X'Trapolis 100 from Flinders Street through Richmond, East Richmond and Burnley, over the Yarra, to Hawthorn: about
six kilometres of real track, with signals, speed limits, doors, a timetable and a score. It can also be watched while it drives itself.

- `lib/driving.cap`: how the train moves and every rule of the game, in Capstan with fixed-point numbers. `programs/checks.cap` checks it.
- `lib/route.cap`: the line's heights and stops, written by `web/world/route.py`.
- `programs/bake.cap`: prints the carriages (`../keel-twin/metro`, `../keel-twin/lib/rail`) and Flinders Street's building as triangles; `web/pack_shapes.py` packs them.
- `web/world`: cuts track, bridges, platforms, buildings, water, trees and heights out of open maps into one file of 1.8 MB.
- `web/world.js` gives those sides; `web/draw.js` and `web/shaders.js` draw them in WebGL 2 with three shadow maps; `web/train.js` places trains and signals; `web/sound.js` works the sound
  out from speed, effort and where each axle is; `web/play.js` is the page. Sky, haze and finish are `../keel-live/light.js`.

Sources are in [SOURCES.md](SOURCES.md), with what is real and what is made up.

## Building

    make native
    research/keel-rail/check.sh           # the rules, and the page if its data is baked
    research/keel-rail/web/bake.sh DIR    # fetches maps, surfaces and trees into DIR (about 300 MB) and makes the page's data
    research/keel-rail/web/build.sh       # the rules to WebAssembly, and the page into build/page

The data needs Python with numpy, scipy, shapely, pyproj, pyarrow, rasterio, cv2 and PIL, `pip install ziglang==0.13.0`, and Node with Playwright. None of it is kept in the repository.

## What it does not do

No people stand on the platforms or sit in the train. Doors do not move on the outside of the carriages. There is no night. Points, crossings and overhead wire are simplified. Speed on a
real phone's graphics chip has not been measured: the checks draw in software. The pictures were not laid beside photographs of the line, because no photograph site could be opened from here.
