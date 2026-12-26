# Keel flight: First Solo

A game for a web page. You sit in a turboprop trainer the size of a PC-21, take off from Avalon, fly eleven rings round the You Yangs, come
home over the bay and land. Rules, flight, screens and cockpit are Capstan; a browser runs them as WebAssembly.

It is a game. It says nothing about how the real aircraft flies and is not for training. No defence force or manufacturer made or approved it,
and it uses no badge, serial or service's colours. What it may hold is in [the twins' SCOPE.md](../keel-twin/SCOPE.md); where each figure
comes from, and what is invented, is in [SOURCES.md](SOURCES.md).

## Build and play

```sh
make native
pip install ziglang==0.13.0 numpy pillow rasterio pyproj pyarrow shapely scipy opencv-python-headless mercantile mgrs
research/keel-flight/web/bake.sh      # shapes from the twins, and the land from open data: about 400 MB and five minutes the first time
research/keel-flight/web/build.sh     # the rules, and the page: build/page
python3 research/keel-flight/web/one_file.py research/keel-flight/build/page first-solo.html      # the same in one file, for keeping: slow to open on a phone, so put `build/page` itself on the web
```

Serve `build/page` as plain files, or open the single file. `check.sh` builds and checks everything; the page's own check needs Node and
Playwright and is left out, saying so, without them.

## What is where

| File | What it does |
|---|---|
| `lib/flying.cap` | lift, stall, drag, propeller, controls, three sprung wheels; whole numbers, so every machine flies the same flight |
| `lib/pilot.cap` | a patient pair of hands, for checks and for landing the flight that is shown |
| `lib/sortie.cap` | the rings, the score, the help, and what to do next |
| `lib/crash.cap` | what becomes of her when she hits something: fourteen parts with a mass and a strength at each joint, on the shared physics engine, `../keel-physics` |
| `lib/glass.cap`, `lib/dials.cap` | drawing on a screen; the seven screens and the head-up display |
| `lib/outside.cap` | the aircraft from outside: body, spinner, canopy, fin and exhausts |
| `lib/cockpit.cap` | the cockpit, with a stick, levers and pedals that move |
| `lib/country.cap` | the runway, its paint and its tower, and rough hills for the checks |
| `web/land/` | cuts real land for a game out of open satellite pictures, heights, trees, buildings and roads, for any place: see [its README](web/land/README.md) |
| `programs/` | the checks, a ray-traced picture from the seat, and `bake.cap`, which writes what the page draws; `noises.cap`, which works out what it sounds like |
| `web/` | the join to WebAssembly, the renderer (`draw.js`; `land.js` for the country, and `../keel-live/light.js` for sky, light and finish, shared with the outback game), and hands, sound and words (`play.js`). `crash.js` shows a crash, live and then slowly, with its dust and parachutes. What is written over the picture is Shroud's display, `examples/shroud/huds`, told how things stand by `display.js`; plain boxes stand in if it cannot open. The menu is the switch panel in `examples/shroud/menus`, with plain buttons behind it if it cannot be shown |

`web/capstan_rt.h` is a stand-in for the Capstan runtime, not the runtime, and carries none of its assurance.

## Limits

- On a simulated 10 Mbit phone connection the menu shows in about 2 seconds, and about 4 MB is fetched before flying; the rest comes as it is needed.
- Speed on a real phone or graphics card has not been measured; the page was tried in Chromium with software drawing. A slow machine gets a coarser picture.
- The sounds are worked out from physics by `../keel-physics/lib/propeller.cap` and `wheels.cap`, and nothing is recorded: propeller, air on the canopy, tyres, touchdown and the shaking of a stall. **Missing: the engine, its exhaust, the gears and the brakes.** How loud each is beside the others is set by hand. The propeller's turns, the weight of the canopy, the tyres and the hull's pitches are supposed. Only the sound from the seat was compared with a real aircraft, by its spread from low to high; nobody has yet judged any of them by ear. The chime at a ring is a struck steel bar; the stall warner is a plain tone. A crash is heard as the landing's thump and the wheels' rumble at other speeds: no sound of its own yet.
- No wind; the bumps in the air near the ground are invented.
- **A crash is game physics with invented strengths**, not a model of how any real aircraft breaks. Nothing in it is told to break: parts give where the forces are more than the invented strength of their joints. How heavy each part is and what its joints and skin bear are guesses, marked so in `lib/crash.cap`. The parts are solid blocks, so metal does not tear or crumple finely; the folds that are drawn in dented skin are decoration, their depth is not. No fire. Buildings do not break. A tree's leaves do not stop her, only its trunk and lowest limbs.
- Nobody is hurt: where she strikes hard the crew have left by parachute, and otherwise they climb out.
- The land is what a satellite saw in December 2026, at 10 m to the pixel. Detail finer than that, and how each building looks, is worked out and not seen.
- The aircraft's body is shaped here by eye, its wings and wheels are the twins', and the cockpit follows the maker's public photographs by eye only.
