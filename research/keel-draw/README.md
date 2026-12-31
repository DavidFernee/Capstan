# The shared renderer

One way of drawing for every Capstan game, on the graphics card: light, shadow, skin, cloth, water and sky. It is step 1 of the plan for the Capstan Games Engine. A game says what there is and where; how it looks is decided here, in Capstan.

**Status:** research. The Big Wet and First Solo (`research/keel-flight`) run on it, each on a trial page, and Flotsam is moving to it. It has been timed only on a computer without a graphics card, so nothing here says yet how fast it is on a real one.

## For a game with a page

```js
const scene = await Scene.open({ canvas, wasm, light: false, near: .1, far: 7000 });     // metres; light: true for a phone
scene.weather({ rain: 1, storm: .9 });
scene.person(5, bytesOfKlp, colour, slope);          // one of the shared people, research/keel-people
scene.draw(was, now, between, seconds);              // two of the game's lists, and how far it is from one to the other
```

`make.sh OUT.wasm` makes the renderer; the page also needs `web/screen.js` and `web/scene.js`. A page that used keel-live's `live.js` can use `web/live.js` in its place: it is called in the same way, and also takes `scene`, the bytes of `scene.wasm`. `lib/scene.cap` says at its top what is in a game's list. `lib/sea.cap` adds open water, and `lib/people.cap` the shared people with 66 bones.

## For a game in the open air

`lib/land.cap` draws real country: satellite pictures laid over one another, from the whole district down to tiles 2 km wide, with heights, water, grass, houses and gums near and far. `research/keel-flight/lib/drawn.cap` shows how a game with its own look puts these together with its own shaders.

## For a shader of one's own

`research/keel/examples/drawing.cap` is a whole one, and needs no graphics card. A shader is written as sums on `KeelTone`s, in thousandths.

## What a shape must be

- **Ways point outward.** The way at each corner of a solid points out of it. Shine at an outline is decided by it: a way that points inward leaves the part dull. Shapes that come in the game's list are put right as they load, where they are closed; shapes packed by the page are not.
- **Two sheets back to back are fine.** Each is drawn only from its own side, so they don't fight for the same place. A single open sheet is drawn from both sides.

## Steadiness

Each picture is taken from an eighth of a dot further on, and laid over those before it, moved to where things now are (`dr_steadied` in `lib/finish.cap`). That smooths edges and fine grain without more samples. A dot that has changed takes the new colour at once, as far as its neighbours allow. What is drawn in the close slice of the depths goes with the screen, as something held does, or with the one thing it is part of: `dr_steadied` takes that as `rides`, and First Solo gives the aeroplane, seen from its seat or from outside. Without it a thing that moves by itself leaves its thin parts half faded. What goes by fast is taken more from the new picture, so that ground rushing past stays sharp. Rain, smoke and flashes are drawn after it, so they leave no trail. Two players each have their own.

What must last from one picture to the next has to be made before the first: `web/door.c` clears whatever a picture allocates.

## What goes to the card

A list of whole numbers. There are fourteen orders and no others:

| | Order | | Order |
|---|---|---|---|
| 1 | a program: two shaders, as numbered steps | 8 | forget a picture, a shape or rows |
| 2 | a shape, in numbers | 9 | where to draw: a picture, a shadow or the screen |
| 3 | a shape packed by the page | 10 | settle the edges |
| 4 | an empty picture | 11 | constants |
| 5 | fill a picture with numbers | 12 | which picture a shader looks at |
| 6 | a picture's smaller sizes | 13 | draw |
| 7 | rows, one for each copy of a shape | 14 | the shape of one of the shared people |

So these cannot be said:

- **A shader from text.** Shaders are steps, and `screen.js` spells each from its own fixed list of words. Nothing a player types can become part of one.
- **A made-up picture, shape or program.** Their names come only from the call that made them.
- **Reading back.** There is no order for it, so no rule of a game can depend on what a card drew. Rules and physics stay the same on every machine.
- **A shader that never ends.** Every repeat has a number, and the work for one pixel is counted and capped.

The compiler refuses the programs in `refused/`. `screen.js` checks every list again, because a list could be spoiled after Capstan made it: numbers out of range, corners, rows and constants past the end, steps used before they are made.

## What stays outside Capstan's protection

- **The browser, the graphics driver and the card.** A fault in them is out of our reach. The checks above keep a list from asking for what it should not.
- **The JavaScript**: `screen.js` (which reaches the card) and `scene.js` (which hands over lists). They are checked by tests, not by the compiler. `live.js` is only for pages that came from keel-live.
- **The page's glue**, `web/door.c` and `web/capstan_rt.h`: C that stands in for Capstan's runtime in a browser. It has not been proved to do as the real one does. The module it makes asks the page for nothing.
- **Pictures the page brings.** The browser decodes them.
- **How the picture looks to the last dot.** Cards round differently. The exact drawing does not.

## Capstan's own drawing

`lib/exact.cap` draws the same list with whole numbers alone, the same to the last bit on every machine. It is the reference, and is far too slow for play. Card against exact, dots more than 16 of 255 apart:

| Picture | Dots |
|---|---|
| a floor and a ball | 0.01% |
| sky | none |
| grain of materials | 0.45% |
| open water | 0.82% |
| what the shared people wear, on posts | 0.18% |
| The Big Wet, a hut | 0.16% |
| The Big Wet, a valley in a storm | 1.37% |

Of the valley's 1.37%, all but 0.02% lie at an outline, where the card is no further out than the next dot of the exact drawing.

The first five are in `tests/check.sh`. The Big Wet's were drawn at 480 by 270 with small pictures of grain and sky, one sample to a dot and no sharpening of slanting pictures, because the exact drawing has neither. A whole shared person has not been compared, only seen. All of these used a card simulated by the processor.

## Phones

The same engine with a lighter picture: `keel_light()` in place of `keel_full()`. Both are one list of settings, `KeelFineness`. `scene.ease` lightens the picture while a game runs. Nothing in the list changes play.

## Checks

`tests/check.sh`, after `make native`: about a minute. It needs Playwright with a browser.

## Known limits

- The picture differs from the old one in where puddles, camouflage and grass lie, because the noise is worked out another way.
- The phone's grass is paler and coarser.
- A few faint streaks of rain can show under a roof.
- An outline that comes into sight from behind something is rough for a few pictures, until it is steadied.
- The shared people take one dye for two parts that `figures.js` dyes separately.
- The renderer holds about 100 MB in a page with The Big Wet's country, beside what the card holds. It stays level when the country changes.
