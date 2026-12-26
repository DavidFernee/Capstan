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
| `programs/crew.cap` | the two in her: people of Keel's athletes, sat in her seats, their suits hung on them as they sit |
| `lib/pilot.cap` | a patient pair of hands, for checks and for landing the flight that is shown |
| `lib/sortie.cap` | the rings, the score, the help, and what to do next |
| `lib/crash.cap` | what becomes of her when she hits something: fourteen parts with a mass and a strength at each joint, on the shared physics engine, `../keel-physics` |
| `lib/heard.cap` | what she sounds like, sample by sample: propeller, engine, gears, air, cabin, tyres, blows and scraping |
| `lib/glass.cap`, `lib/dials.cap` | drawing on a screen; the seven screens and the head-up display |
| `lib/outside.cap` | the aircraft from outside: body, spinner, canopy, fin and exhausts |
| `lib/cockpit.cap` | the cockpit, with a stick, levers and pedals that move |
| `lib/country.cap` | the runway, its paint and its tower, and rough hills for the checks |
| `web/land/` | cuts real land for a game out of open satellite pictures, heights, trees, buildings and roads, for any place: see [its README](web/land/README.md) |
| `programs/` | the checks, a ray-traced picture from the seat, and `bake.cap`, which writes what the page draws; `noises.cap`, which works out the two notes for a ring |
| `web/` | the join to WebAssembly, the renderer (`draw.js`; `land.js` for the country, and `../keel-live/light.js` for sky, light and finish, shared with the outback game), and hands, sound and words (`play.js`; `hear.js` plays what `lib/heard.cap` works out). `crash.js` shows a crash, live and then slowly, with its dust and parachutes. What is written over the picture is Shroud's display, `examples/shroud/huds`, told how things stand by `display.js`; plain boxes stand in if it cannot open. The menu is the switch panel in `examples/shroud/menus`, with plain buttons behind it if it cannot be shown |

`web/capstan_rt.h` is a stand-in for the Capstan runtime, not the runtime, and carries none of its assurance.

## Limits

- On a simulated 10 Mbit phone connection the menu shows in about 2 seconds, and about 4 MB is fetched before flying; the rest comes as it is needed.
- Speed on a real phone or graphics card has not been measured; the page was tried in Chromium with software drawing. A slow machine gets a coarser picture.
- The sound is worked out from physics as she flies, by `lib/heard.cap` on `../keel-physics/lib/propeller.cap`, a fiftieth of a second at a time (`web/hear.js`), and nothing is recorded: the propeller and the wakes that strike the canopy, the shaft's turning under its governor, the fire's rumble, gears and gas generator, air on the canopy, legs and flaps, tyres, a stall's shaking, the cabin's ringing, and metal crumpling and scraping in a crash. It costs about a fifth of one processor in the container. **Set against recordings of real propeller aircraft** (ESC-50, a yardstick only, not kept here), sharing the loudness out by octave, 125 to 4,000 Hz, in dB below the whole: from the seat at cruise -3 -7 -6 -13 -28 -40, a recording from a seat -4 -4 -11 -20 -25 -37; from outside -3 -8 -8 -12 -16 -19, recordings of aircraft flying by -8 -5 -6 -8 -12 -18 on average. The tones wander by 4 to 6 dB, the recordings' by 4 to 8. The gears' and shafts' loudness, the inside of the engine, the cabin's pitches, the side panels and how hard each wake beats them, how much everything wanders, the bite of the blades from outside and every strength in a crash are supposed. **Missing: brakes, pumps, the radio.** Nobody has yet judged it by ear. The chime at a ring is a struck steel bar; the stall warner is a plain tone.
- No wind; the bumps in the air near the ground are invented.
- **A crash is game physics with invented strengths**, not a model of how any real aircraft breaks. Nothing in it is told to break: parts give where the forces are more than the invented strength of their joints. How heavy each part is and what its joints and skin bear are guesses, marked so in `lib/crash.cap`. The parts are solid blocks, so metal does not tear or crumple finely; the folds that are drawn in dented skin are decoration, their depth is not. No fire. Sheds, hangars and houses give way: walls and roofs are sheets on fixings, in patches that bow, rip open and slow her, and what is left without support falls. Their weights and strengths are guesses at tin on a steel frame and at brick and tiles; at most two buildings in her way can break, a sheet does not strike another sheet, a house's rooms and what is in them are one wall across it and one along it, and the control tower and pylons stay solid. A tree's leaves do not stop her, only its trunk and lowest limbs.
- **The crew are Keel's shared people** (`../keel-athletes`), made again whenever `web/bake.sh` runs, so they are bettered when those are. Who they are, and their suits, helmets and straps, are invented; nobody is a likeness. Hands go with the stick and the power lever, and feet with the pedals, by bending the whole limb towards what it holds, so an elbow does not turn as a real one would. Very close to, a few folds of the suits are dark.
- Nobody is hurt: where she strikes hard the crew have left by parachute, and otherwise they climb out.
- The land is what a satellite saw in December 2026, at 10 m to the pixel. Detail finer than that, and how each building looks, is worked out and not seen.
- The aircraft's body is shaped here by eye, its wings and wheels are the twins', and the cockpit follows the maker's public photographs by eye only.
