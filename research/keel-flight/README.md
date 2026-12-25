# Keel flight: First Solo

A game for a web page. You sit in a turboprop trainer the size of a PC-21, take off from Avalon, fly eleven rings round the You Yangs, come
home over the bay and land. Rules, flight, screens and cockpit are Capstan; a browser runs them as WebAssembly.

It is a game. It says nothing about how the real aircraft flies and is not for training. No defence force or manufacturer made or approved it,
and it uses no badge, serial or service's colours. What it may hold is in [the twins' SCOPE.md](../keel-twin/SCOPE.md); where each figure
comes from, and what is invented, is in [SOURCES.md](SOURCES.md).

## Build and play

```sh
make native
pip install ziglang==0.13.0 numpy pillow
research/keel-flight/web/bake.sh      # shapes and the ground's pictures, from the twins
research/keel-flight/web/build.sh     # the rules, and the page: build/page
python3 research/keel-flight/web/one_file.py research/keel-flight/build/page first-solo.html      # the same in one file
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
| `lib/cockpit.cap` | the cockpit, with a stick, levers and pedals that move |
| `lib/country.cap` | Avalon and what is round it, made light enough to draw quickly |
| `programs/` | the checks, a ray-traced picture from the seat, and `bake.cap`, which writes what the page draws |
| `web/` | the join to WebAssembly, the renderer (`draw.js`), and hands, sound and words (`play.js`) |

`web/capstan_rt.h` is a stand-in for the Capstan runtime, not the runtime, and carries none of its assurance.

## Limits

- Speed on a real phone or graphics card has not been measured; the page was tried in Chromium with software drawing. A slow machine gets a coarser picture.
- No wind or weather. Hitting a tree or a building does nothing.
- The hills are shaped by eye, and the canopy's frame is left out.
