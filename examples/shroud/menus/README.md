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

## Sound

Nothing is recorded. `sound/noises.cap` works out each sound when the page opens, one after another, about a second and a half for all of them, from what
the thing is made of: the pitches of a steel door, a panel or a matchbox; the push of a bolt, a switch or a raindrop landing; a hinge that
sticks and slips; bubbles in puddles; a crooked lightning channel; a propeller's blades and their wakes; the echo of a bare cell. It builds on the physics
library's `struck.cap`, `thunder.cap`, `propeller.cap` and `real.cap`, copied here until they are on `main`. `web/sound.js` only plays, and knows nothing of menus, so a
game may use it for its own sounds.

`tests/shroud/noises.cap` checks pitches, drop speeds, bubbles, echo and how rough thunder and the propeller are against formulas and published figures. No finished sound
has been compared with the real thing. Damping, sizes, speeds, and how loud each is beside the others, are our choices. A browser stays
silent until the first click, tap or key, and does not count a gamepad's button as one.

## Putting one in a game

`web/front.js` puts a menu over a page that already has a game in it, with the words, the small print and a sheet for the controls; its top
says how. `sh build.sh cell` builds one menu and the sounds, without the page. Underneath it is:

    const menu = await Menu.open({ canvas, wasm, sounds, line, things, tell: [[3, 7]], on: (id, value) => { ... } });

`line` shows the words for what is under the hand; `things` is an empty element, kept in the page but out of sight, that is filled with real
buttons for Tab and screen readers. `sounds` is `build/menu-sounds.wasm`; leave it out for silence, or give `sound`, a player the game already has
open, to have the menu use that and leave it open. `on` hears each act: a choice, switch or dial by its number (the constants at the top of each menu), then
100 more than the choice when its closing scene has finished, which is when the game should start. `menu.tell(what, value)` sets
something from the game: 2 two players, 3 loudness, and for the map 10 and 11 where the player is, in thousandths of the sheet; for the
panel 10 the time in minutes since midnight and 11 the best score. `menu.pause(true)` stops it, `menu.close()` ends it.

People who ask their device for less motion get no lightning, lamp flicker, rain or shaking.
