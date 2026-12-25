# Game menus made of things

Three menus for two Capstan games. Each is an object in its game's world, not a list on a panel.

| Menu | For | What it is |
|---|---|---|
| `cell.cap` | The Big Wet, the start | A cell wall in the dark. You hold a match; the choices are scratched in the paint. The way out opens the door |
| `map.cap` | The Big Wet, paused | A wet map on the Bushmaster's bonnet, under a torch. Places on it are the choices |
| `panel.cap` | First Solo | A cold cockpit panel: battery on, choose the flight, lift the cover, start |

`sh examples/shroud/menus/build.sh` makes `build/menus.html`, one file with nothing to fetch. It needs `make build/capstanc` and
`pip install ziglang`. Every surface is worked out by Capstan when the page opens; there are no pictures in the file. The country on the
map and the cockpit panel are invented.

## Who does what

`lib/shroud/stage.cap` decides what is chosen, `lib/shroud/relief.cap` makes the surfaces, and each menu says where things lie and how
they move. `web/menus.js` lights the result with WebGL 2 and carries mouse, touch, keys and a gamepad. `web/capstan_rt.h` is a copy of the
runtime stand-in from `research/keel-live` (not on `main` yet). It is not the Capstan runtime and carries none of its assurance.

## Putting one in a game

    const menu = await Menu.open({ canvas, wasm, line, things, tell: [[3, 7]], on: (id, value) => { ... } });

`line` shows the words for what is under the hand; `things` is an empty element, kept in the page but out of sight, that is filled with real
buttons for Tab and screen readers. `on` hears each act: a choice, switch or dial by its number (the constants at the top of each menu), then
100 more than the choice when its closing scene has finished, which is when the game should start. `menu.tell(what, value)` sets
something from the game: 2 two players, 3 loudness, and for the map 10 and 11 where the player is, in thousandths of the sheet; for the
panel 10 the time in minutes since midnight and 11 the best score. `menu.pause(true)` stops it, `menu.close()` ends it.

People who ask their device for less motion get no lightning, lamp flicker, rain or shaking.
