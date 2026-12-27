# keel-live: a Capstan game in a browser

The shared part between a game written in Capstan and a web page. The game keeps every rule, position and word; this folder turns what it says into a
picture and carries keys, fingers and gamepads to it. `research/keel-outback` is the first game on it.

| File | What it is |
|---|---|
| `live.c` | Joins the C that `capstanc` made to the page. One function out for each `live_` function in |
| `capstan_rt.h` | A stand-in for the Capstan runtime in WebAssembly. Checks are kept. It is not the runtime and carries none of its assurance |
| `live.js` | WebGL 2: ground, water, shadows, sky, haze, grass, dust, one or two views; the clock; the hands |
| `light.js` | for any WebGL 2 page, with no game in it: a sky of scattered light and cloud worked out once and used for haze, light and reflections; tiling close-up surfaces and leaf cards made on the graphics card at start; the finish (hollows darkened, glow, film). `page.py` puts it before `live.js` |
| `bake.cap` | Packs Keel triangles, once and natively, for the page |
| `page.py` | Puts it all in one HTML file with nothing to fetch; and, for a server, the same as a small page with the heavy parts in files beside it |
| `replay.js` | Presses in WebAssembly what a native run pressed and compares the two games number by number |

## What a game provides

A `struct Game` and these functions. Every length is whole: places are in 1/16 mm, directions in 2^-24, presses in thousandths. y is up.

| Function | What it does |
|---|---|
| `Game live_open(int seed,int players)` | Makes everything the game will ever keep |
| `void live_press(Game g,int player,int what,int much)` | A hand moved: channel `what`, -1000 to 1000. The game must hold the values to that itself |
| `void live_step(Game g)` | One sixtieth of a second. **It may allocate nothing.** The stand-in stops the program if it does |
| `List<int> live_frame(Game g)` | What is to be seen now, below |
| `int live_get(Game g,int player,int what)`, `string live_say(…)` | Numbers and words for the page |
| `int live_models(Game g)`, `List<int> live_model(Game g,int k)` | Shapes that never change, below |
| `int live_reach(int k)` | How far off copies of shape k are drawn, m |
| `List<int> live_scatter(Game g)` | Copies that stand about: shape, x, y, z in mm, turn in 1/4096, size in thousandths |

**A frame**, in order: how many views, then 13 numbers each (eye; right, up and forward; focal length in thousandths of half the picture's height); how
many things that move, then 14 each (shape, place, three axes, colour); how many puffs of dust or spray, then 5 each (place, size, colour with how thick in
the top eight bits); and, if the game wants them, how many flat triangles of plain colour, then 11 each (which views, one bit each; colour as for puffs;
three places); how many people, then 374 each (shape, colour, then for each of thirty-one bones its place in 1/16 mm and three axes: thirteen of the body, twelve that lie at joints and turn half as far, then hands, wrists and fingers by sides); how many lamps, then 5
each (place, reach in mm, colour). Bits 24 and 25 of a thing's or person's colour hide it from the first or second player, 26 takes away its shadow and
27 draws it in front of everything, for what is in the hand. The page draws between the last two frames, so motion is smooth at any rate.

**A shape**: 0, or 1 for a square of ground; where it starts; how many 1/16 mm to a unit; corners along a side, for ground; corners; triangles; then eight
numbers a corner (place, direction in 1/16384, colour, stuff) and three a triangle. Stuffs: 0 dull, 1 earth, 2 leaf, 3 coat, 4 pane, 5 steel, 6 water,
7 rubber, 8 ribbed sheet, 9 indoors, 10 glows, 11 tarmac, 12 cloth, 13 skin, 14 wood, 15 to 18 see `live.js`, 19 cloth with a printed pattern, 20 hair, 21 eyes, 22 leather and rubber. Squares of ground come first, row by row, and send no triangles.

**Weather**: `sun`, `sunlight`, `cover`, `storm`, `dust`, `under`, `gap`, `lift` and `strength` paint the sky (`light.js`); `exposure`, `contrast`, `glow` and `warm` set the finish; `rain`, `wind`, `wetair` and `flash` the storm. All are changed with `live.weather`; `dry(player)` tells the page who is under a roof. `plain: true` asks for smaller pictures, for phones.

**Packed shapes**, from `bake.cap`, have numbers from 1000. A corner is twelve bytes and a triangle twelve; the file says how.

## For a flight

The eye may roll and pitch freely, places are taken from the eye before they reach the graphics card, and `far` above 20,000 m switches to logarithmic
depth. That path and the plain triangles have not been used by a game yet, so expect to find faults in them.
