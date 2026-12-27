# Flinders Street to Hawthorn, and to Mernda

A train simulator that runs in a browser. The player drives a six-car X'Trapolis 100 from Flinders Street through Richmond, East Richmond and Burnley, over the Yarra, to Hawthorn: about
six kilometres of real track, with signals, speed limits, doors, a timetable and a score. It can also be watched while it drives itself.

The Mernda line is there too, all 25 stations of it, about 35 km. It is cut in five legs (to Clifton Hill, Preston, Keon Park, Epping and Mernda); the page fetches the next while the train nears
the end of one, and changes over while it stands at that platform. A drive may start at any of the five.

Some days buses replace trains on part of the Mernda line. The train ends where the works begin, the player drives the bus past them by real streets (32 km of them, Clifton Hill to Mernda) and takes the
next train on. How often depends on the Premier chosen on the menu; [SOURCES.md](SOURCES.md) says how that is worked out and what of it is invented. A bus can also be driven from the start.

- `lib/bus.cap`: the bus: its motion on a street, kerbs, stops, doors and a driver. `programs/bus_checks.cap` checks it. `web/world/roads.py` finds its way, `web/bus.js` is its cab, stops and passengers, and
  `programs/bake_bus.cap` prints it for `web/pack_car.py`.
- `web/test/bus.mjs ADDRESS [LEG...]` drives the bus along each leg: stops, lane, comfort, ground under the wheels, nothing in the way. `web/test/shut.mjs ADDRESS` goes by train, bus and train again, and tries each
  Premier ten thousand times. `ADDRESS?leg=2&shut=3` shuts one leg by hand.
- `lib/driving.cap`: how the train moves and every rule of the game, in Capstan with fixed-point numbers. `programs/checks.cap` checks it.
- `lib/wreck.cap`: what happens when the train reaches the train in front, or a car on the line. The physics is `lib/pileup.cap` and `lib/crumple.cap`, copied unchanged from `keel-physics`
  (#1358, at 623449c1b; its CRASH.md says how it does against real crash tests). `web/crash.js` shows what they work out: crushed ends, dust, bits, and the same again slowly.
- `lib/route.cap`: the line's heights and stops, written by `web/world/route.py`.
- `programs/bake.cap`: prints the carriages (`../keel-twin/metro`, `../keel-twin/lib/rail`) and Flinders Street's building as triangles; `web/pack_shapes.py` packs them.
- `lib/grand.cap`: more of Flinders Street's building, laid over the twin's.
- `programs/bake_car.cap` and `web/pack_car.py`: the crossing's car, from `../keel-twin/road`, made light enough for a page.
- The passengers are twelve of Keel's shared people (`research/keel-people`, #1419), with nothing of them made here. `people/passengers.txt` says who, `people/passenger_ways.cap` how they stand, walk,
  hold a strap and sit, kept to what a body can do. `web/people.py` packs them and `web/people.js` places them, drawn by the shared `figures.js`. Nobody is ever put on the tracks.
- The mirror outside the cab and the camera in the saloon are the same scene drawn small from another eye, one of them every few frames (`reflect` in `web/draw.js`).
- `web/test/gauge.js`, run by `web/check.mjs`, looks along the whole line for anything built where a train goes, and that trains the other way keep to a track of their own.
- `web/check.mjs` also looks from the cab along the line, that nothing of the far country shows over the rails.
- `web/check.mjs` also checks that a train or a car standing on the line can be seen from the cab before it is hit, and that its distance is right.
- `../keel-twin/lib/rail` is copied from #1346, except that `lettered` is called `rail_letters` here: another library has that name too.
- `lib/ways.cap` and `lib/ways`: the same for the five legs to Mernda, written by `web/world/ways.py`. `web/test/times.mjs` finds the timetable by letting the driver in the rules drive each leg.
- `web/world/legs.py`, `north.py`: where each leg runs and its stops. Rail heights are fitted: near the ground, no steeper than 2.2 in 100, over the streets the map says it crosses and under the bridges.
  `LEG=clifton python3 cut.py MAPS PAGE` cuts one; without `LEG` it is Hawthorn's. `web/bake.sh` does not fetch the Mernda maps yet.
- `web/test/legs.mjs ADDRESS`: drives a served page from Flinders Street to Mernda in one go, and looks along each leg for anything in a train's way.
- `web/world`: cuts track, bridges, platforms, buildings, water, trees and heights out of open maps into one file of 1.8 MB.
- `web/world.js` gives those sides; `web/draw.js` and `web/shaders.js` draw them in WebGL 2 with three shadow maps; `web/train.js` places trains and signals; `web/sound.js` works the sound
  out from speed, effort and where each axle is; `web/play.js` is the page. What the driver reads is Shroud's display (`examples/shroud/huds/rail.cap`), told how things stand by `web/display.js`. Sky, haze and finish are `../keel-live/light.js`.

Sources are in [SOURCES.md](SOURCES.md), with what is real and what is made up.

## Building

    make native
    research/keel-rail/check.sh           # the rules, and the page if its data is baked
    research/keel-rail/web/bake.sh DIR    # fetches maps, surfaces and trees into DIR (about 300 MB) and makes the page's data
    research/keel-rail/web/build.sh       # the rules to WebAssembly, and the page into build/page

The data needs Python with numpy, scipy, shapely, pyproj, pyarrow, rasterio, cv2 and PIL, `pip install ziglang==0.13.0`, and Node with Playwright. None of it is kept in the repository.

`web/bake.sh` leaves the people out unless `DIR/people` holds what `people/passengers.sh` wrote; making and packing them needs `pip install scikit-image meshoptimizer fast-simplification scipy trimesh embreex xatlas pymeshlab`.
When the shared people change, run `people/passengers.sh TREE BUILT DIR/people` from a checkout of them (with this branch's `research/keel-people/lay.py`, which is newer than people number 3's), then `web/people.py DIR/people build/page`.

## What it does not do

The streets have parked cars but no moving traffic, and no traffic lights to stop for. A bus can climb a kerb but does not crash.

How an X'Trapolis 100's ends crush is not published, so it is supposed; how far a real one would crumple may be very different. Carriages do not bend in the middle or lose whole parts, and one that
falls over does not touch a train on the next track. How much each end is crushed is worked out; the dust and bits are for show. The folds keep the metal's length and follow a US crash test of an older carriage (SOURCES.md); how long a fold is, is supposed. After a hard crash the carriages are drawn empty. There is no
night. Points, crossings and overhead wire are simplified. Speed on a real phone's graphics chip has not been measured: the checks draw in software. Nobody has judged the sound by ear.
Hands held up do not quite meet a strap, and a sleeve on a raised arm is a little rough close up.
