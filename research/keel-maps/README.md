# Road to Beersheba

**Status:** research prototype, stacked on `lane/keel/saddle`. Playable.

A war game of Palestine, July to November 1917. The player is Allenby. The rest is history to read: fifteen stages of the campaign and six hours of the battle.

| File | What it holds |
| --- | --- |
| `game.cap` | The rules, the enemy and the state: whole numbers in lists that never grow. The same seed and orders give the same war |
| `game_view.cap` | The live board and every word the player reads |
| `game_checks.cap` | 1,200 wars played by four kinds of commander, with the state checked after every turn |
| `forces.cap`, `stages.cap`, `ground.cap` | Units, positions and places from the histories |
| `chart.cap`, `campaign.cap`, `page.cap` | The staff maps and the page |
| `relics.cap`, `capitals.cap`, `menu.cap` | The menu picture and its lettering |
| `web/` | What a browser needs that is not Capstan: a runtime stand-in and bridge (C) and a page script (JavaScript). No rule of the game is there |

`build.sh` draws the maps and the page, `build-game.sh` makes the browser game (it needs `pip install ziglang`), `build-menu.sh` renders the menu picture. All write to `build/campaign`.

**Capstan-only policy:** `web/` is an exception of the kind `research/keel-k7` proposes, for the same reason: Capstan has no WebAssembly target. The stand-in runtime is not Capstan's and carries none of its assurance. Approval: not given.

**Found on the way:** the HTML checker cannot follow `<select>`, so the page script makes that one control.

Positions are reconstructed from published histories. Strengths in the game are rough steps. No badge, insignia or existing artwork is copied. Map lettering is DejaVu Serif, cut down to Latin (`fonts/`, with its licence).
