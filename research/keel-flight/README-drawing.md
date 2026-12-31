# First Solo on the shared renderer

This part draws First Solo, the flight game over Avalon, through the shared renderer in `research/keel-draw`. The game itself is on another branch (draft pull request #1372). Its rules, crash, sound and display are not changed.

| | |
|---|---|
| `lib/drawn.cap` | what First Solo looks like: the aeroplane, cockpit, glass, rings, wreck and dust, over the renderer's own country and sky |
| `web/draw_web.cap`, `web/draw_web.c` | how the page calls it |
| `web/make_draw.sh OUT.wasm` | builds it |
| `web/painter.js` | tells it where everything is, in place of `light.js`, `land.js` and `draw.js` |
| `web/drawn_crash.js` | the same for a crash; loaded after `crash.js` |

**To move the game's page to it:** build `draw.wasm` beside the page, add `keel-draw/web/screen.js`, `painter.js` and `drawn_crash.js`, and in `index.html` load `screen.js` and `painter.js` where the three old files were, and `drawn_crash.js` after `crash.js`.

**Check:** `tests/check.sh PAGE`, where PAGE is the game's built page. It builds the picture, draws the cockpit, the aeroplane going by and a crash, and fails on any error, an empty picture, or a moving picture that differs too much from the same one at rest. About a minute.

**What differs from the old drawing**

- Painted lines and instruments are cleaner, because edges are steadied over several pictures.
- Which walls a house has is chosen again, so some brick houses are now pale and the other way about. A house keeps its walls when it breaks; before, they could change.
- Small clods and tufts lie in other places.

**Not known yet:** how fast it is on a real graphics card. Without one it takes about one and a half times as long as the old drawing, nearly all of it in the ground.
