# Heads-up displays

What three Capstan games write over their pictures, drawn by Shroud. Each has its own typeface, colours and shapes, and shows only what its
player needs at that moment.

| Display | For | What it shows |
|---|---|---|
| `wet.cap` | The Big Wet | Compass, the objective and where it lies, health, rounds as they are fired, who is speaking, who has noticed you, where a hit came from; at the wheel, speed and the road left |
| `solo.cap` | First Solo | From outside: speed and height tapes, horizon, where she is really going, power, wheels, flaps. Always: each ring flown or missed, the way to the next, what to do now |
| `rail.cap` | Flinders Street to Hawthorn | Speed against the limit, the next limit and signal and how far off each is, a train or a car standing on the line ahead (red once full braking would only just do), the line and its stops, the timetable; as a platform comes, where the train will stop if nothing changes |

`sh examples/shroud/huds/build.sh` makes `build/hud-wet.js`, `hud-solo.js` and `hud-rail.js`, about 200 kB each with nothing to fetch. It needs
`make build/capstanc` and `pip install ziglang`. Nothing here follows a real aircraft's, vehicle's or railway's display.

## Who does what

`lib/shroud/hud.cap` cuts the letters, lays out words and makes a list of marks for each frame. Each display says what goes where. `web/hud.js`
draws the marks with WebGL 2: every mark is one small shape whose edge is worked out for each pixel, so it is sharp at any size, and each
carries a dark edge, so it can be read over snow or a night sky. The browser decides nothing about the layout.

## Putting one in a game

    const h = await Hud.open({ over: box, touch, pressed: 28, spots: { 1: viewButton, 2: soundButton }, failed });
    h.tell(2, knots * 256);  h.word(0, 'Wheels up: [G]');       // any time; the slots are at the top of the display's .cap file
    h.draw(seconds);                                            // once a frame

In words, `[G]` is drawn as a key and `*this*` in the game's bright colour. The page's own buttons are laid over the places the display draws
for them, so fingers, Tab and screen readers still find real buttons. The canvas itself is hidden from screen readers: keep the words in a
`role="status"` element of the page, as the games do (`Hud.rich` writes them there). `Hud.letters('Name')` gives the page the display's fonts for its own cards.
If the display cannot open, or stops, `failed` is called and the game should show its plain boxes.

It keeps clear of notches, asks for no motion when the reader has asked for less, and holds still the figures a player has to read.

## Limits

- Letters are Latin: ASCII and a few more signs (`hud_char`). Another script needs shaping, which Shroud does not have.
- Sizes are fixed by the screen. A player's own text size is not asked for; `scale` in `Hud.open` is there for a game that offers it.
- Text over a moving picture has no fixed contrast. Dark edges and soft grounds help; nothing measures it.
- Seen in a browser with a software renderer only, not yet on a real phone or graphics card.

The fonts are Barlow Condensed, B612 and Overpass, cut to the letters used by `fonts/subset.py`; all are under the SIL Open Font License, with
the licences beside them. `tests/shroud/hud.cap` checks the library, and `hud_games.cap` runs each display at ten sizes with anything it can be told: no mark
lost, every button on the screen, at least 44 design pixels across and clear of the others.
