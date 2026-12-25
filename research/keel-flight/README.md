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
| `lib/glass.cap`, `lib/dials.cap` | drawing on a screen; the seven screens and the head-up display |
| `lib/outside.cap` | the aircraft from outside: body, spinner, canopy, fin and exhausts |
| `lib/cockpit.cap` | the cockpit, with a stick, levers and pedals that move |
| `lib/country.cap` | the runway, its paint and its tower, and rough hills for the checks |
| `web/land/` | cuts real land for a game out of open satellite pictures, heights, trees, buildings and roads, for any place: see [its README](web/land/README.md) |
| `programs/` | the checks, a ray-traced picture from the seat, and `bake.cap`, which writes what the page draws |
| `web/` | the join to WebAssembly, the renderer (`draw.js`; `land.js` for the country, and `../keel-live/light.js` for sky, light and finish, shared with the outback game), and hands, sound and words (`play.js`). The menu is the switch panel in `examples/shroud/menus`, with plain buttons behind it if it cannot be shown |

`web/capstan_rt.h` is a stand-in for the Capstan runtime, not the runtime, and carries none of its assurance.

## Limits

- On a simulated 10 Mbit phone connection the menu shows in about 2 seconds, and about 4 MB is fetched before flying; the rest comes as it is needed.
- Speed on a real phone or graphics card has not been measured; the page was tried in Chromium with software drawing. A slow machine gets a coarser picture.
- No wind; the bumps in the air near the ground are invented. Hitting a tree or a building does nothing.
- The land is what a satellite saw in December 2026, at 10 m to the pixel. Detail finer than that, and how each building looks, is worked out and not seen.
- The aircraft's body is shaped here by eye, its wings and wheels are the twins', and the cockpit follows the maker's public photographs by eye only.
