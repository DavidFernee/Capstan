# Harbour at dusk: a pilot that works

Schooner's home screen, its files, four small programs and a web browser, to try by hand. Capstan draws every
screen with Shroud and decides everything that happens on them. `build.sh` makes one web page,
`build/schooner-pilot.html` (needs `make build/capstanc` and `pip install ziglang pillow`).

Everything on the invented computer is made up, and nothing is really sent, heard or stored.

## What can be done

- **The menu**, a signal line: press Menu or Escape, or press a thing or a program with the right button. Instead of lists
  of commands it builds one plain sentence, a flag at a time: what, what to do, who with. Only what
  is possible is offered. Before anything is given, sent, taken back or switched on, it says what
  will be different and shows who will be able to open the thing afterwards, then waits for "Do it".
  Type to find; Enter takes the first, Backspace takes the last flag down, arrows move about.
- **My things:** lockers, where things came from, finding by name, pictures or a list. Each thing
  shows who can open it, its marking, its checked kind and its history.
- **Take back** what a program holds, and see the program lose it at once.
- **Give one thing** to a program that asks, on the system's own sheet. What Letters and
  Photographs are given ends when they close.
- **Aldis**, as drawn in `demos/aldis/Aldis.cap`: conversations, contacts, calls, files, identity and
  settings. Type and send a message. A call starts with sound only and the camera waits for its own
  press; the rail says whether Aldis can hear or see you, and its Stop ends both. Sending a thing
  goes through the system's sheet, and stopping part way takes it back. Someone is ticked only once
  the person has compared their number. Nobody answers, and the numbers are invented.
- **Mainmast**, the browser: tabs, back and forward, an address box, and "What it can do", which says
  what every site is held to and what this one tried. Pages are read and drawn by `lib/mainmast`.
  A green shield says what its window keeps to: trusted sites only, with no switch. Pressing it shows the
  list. The pilot's own pages are let in one by one, all but "A page that fights back".
- **The untrusted window:** another site opens only when an administrator agrees on the system's sheet,
  for that site alone, and then in a window of its own, rust-coloured, with a warning that stays. No trusted site
  opens in it, the next approval starts it afresh with the next site, neither window passes anything to the other, and closing it forgets where it has been and
  what was agreed. There is no fingerprint reader here: two buttons stand in for an administrator's
  finger and somebody else's. The real step is proposed in #1448 and not built. Both windows are run by one
  program here; keeping them truly apart is for Schooner's processes.
- **Its pages:** Schooner has no network, so there are five invented or kept sites in `sites/` and any saved page
  you pick. No page can run a program, remember you, or bring in another site.
- **Carry on:** three cards on the home screen. Point at one, or reach it with the keyboard, and an x comes up just
  outside its left corner, and stays 1.2 seconds after the pointer has gone; on a phone it is always there, inside the card. It takes the card off the home screen and touches nothing else, and
  opening the thing again brings it back. The row is a widget: "Turn cards off", above its right end, or the same line
  in the menu, takes all of it away until it is turned on in the menu. A phone has only the menu's line.
- **Change picture**, in the menu: four harbours that move, a lighthouse keeper in the rain, one that follows the hour, or your own picture,
  GIF or video. "Keep it still" stops the movement, and it starts still for anyone whose computer is
  set to show less motion. The clock turns dark over a light picture.
- **Describe one:** a mock-up. Capstan AI can't draw yet; for now a few words choose from the
  pictures already here and how windy it is.

## What is where

| File | What it does |
|---|---|
| `desk.cap` | What is there and what a press does. The rules about who holds what are only here |
| `menu.cap`, `signals.cap` | The menu: its rules, and how it looks. A press counts only if the menu is offering it at that moment. `menu_test.sh` checks the rules |
| `../icons.cap` | Our 30 small icons, drawn from points |
| `../quick.cap` | Plain fills and letters, drawn quickly |
| `papers.cap` | What stands for each document: its own first words, rows or colours |
| `../badges.cap` | The programs' marks |
| `keepsakes/` | Three photographs, and how Keel draws them |
| `living.cap`, [`BACKGROUNDS.md`](BACKGROUNDS.md) | The moving picture, and the format anyone's background is written in: data that can draw and do nothing else. `living_test.sh` checks it |
| `living/`, `harbour-scene/` | The four harbours as that format, and how Keel draws them; number 6 is the lighthouse keeper, made by the movie maker (pull request 1461) |
| `harbour.cap`, `brush.cap` | The first still harbours, `harbour(which, w, h, unit)`, now used only for small prints |
| `screen.cap` | Colours, photographs, buttons, and the band the system draws over a window |
| `home.cap`, `lockers.cap`, `programs.cap`, `aldis.cap`, `sheets.cap` | The screens |
| `talk.cap` | What Aldis knows and does: people, messages, the call and the thing being sent |
| `web_rules.cap`, `web.cap` | Mainmast's window: tabs, where each has been, which sites may be opened, what the person is told, and the untrusted window. `web_test.sh` checks the rules |
| `site.cap`, `sites/` | One site's own program, which sees that page and nothing else, and the pages kept here |
| `host.cap` | Everything whoever shows the screens may call |
| `web/` | The page, and nothing else: no `.cap` file outside it knows there is one |

## Quick on poor hardware

Every press should show something within 50 milliseconds, bring back a window seen before within 100, and fill one never
drawn within 250, on one core about six times slower than a cloud machine's and with no graphics chip. How it is done:

- Only what a press changed is marked as changed, and what a closed window looked like is kept. A window that only
  comes to the front has its band drawn and nothing else (`Layer.band`). `fresh_test.sh` presses at random and checks that
  nothing unmarked has changed, and that a layer drawn in strips is the same as one drawn at once. `fresh_test.sh sums`
  prints a sum of every picture: compare them before and after a change to how things are drawn.
- `../quick.cap` does Shroud's plain fills and letters a run of pixels at a time. The pixels are the same.
- `draw_part` draws a layer in strips, so that the next press is looked for in between, and `draw_frame` gives a window's
  frame at once.
- While nothing happens the page draws the windows nobody has opened yet, and `draw_ahead` readies the menu's letters.
- There are no fades, and the moving picture stops for a quarter of a second after each press.
- The page has two builds, one and two dots to a point, and a plain screen gets the first: a quarter of the pixels.

Measured in Chromium at 1440 by 860, slowed six times: on a plain screen windows open in 40 to 80 milliseconds and close
in 40 to 50, and the menu shows its frame in about 75 and is full in 150 to 290. The frame is a little over the limit. On a
fine screen with no graphics chip, windows open in about 190 and close in 110 to 140, and the menu takes about 900: over it.

## Running it somewhere else

`host.cap` is the whole boundary. It gives layers from back to front; each is drawn when asked
into one shared area as rows from the top left, `0xAARRGGBB`, colour multiplied by alpha. It reads
no file and no clock: fonts and Aldis's sample faces come as bytes (without faces it draws initials) and the time is
told to it. Call `later` about ten times a second while it answers true: something is being sent. For a screen of one pixel to a
point, build with a file that says `DOTS = 1` in place of `../dots.cap`.

## The programs' marks and the icons

A program's mark is a porthole the system draws for the programs it knows: one brass rim, a colour of its own and one
plain sign (a sea chest, words, a sealed letter, a set square and pencil, a print; Find has a glass, and an anchor, a die and
a sail on a globe wait for Anchor, the Game Library and Mainmast). It is chosen by the program's own signed name. Any other
program gets the signal flag of its first letter. A program never supplies a picture of itself. `badge(pen, name, x, y, size)`
in `../badges.cap` draws one at any size, and nothing has to be loaded for it. `photo_print` in `host.cap` takes the
photographs; without them simple drawings are used.

`keepsakes/keepsakes.cap` builds the way `harbour-scene/plates.cap` does, below. Run it as
`keepsakes WHICH DOTS SAMPLES STRIP STRIPS`: 9 to 11 are the photographs (we used
800 dots, 36 samples). 0 to 8 are modelled objects that stood for the programs before the portholes, and aren't used now. Join the strips as `WHICH.png` and run `keepsakes/pack.py`.

All of it is our own drawing. The idea of choosing a thing, then an action, then a target is not new:
Quicksilver and other launchers work that way. The signal line, the words, the look and the menu being
where permission is given were worked out here. Nobody has cleared it against patents.

## The moving harbour

Keel's path tracer draws the parts once, ahead of time: the sky, the shore, a schooner and a ketch, at
dusk, first light, midday and moonrise. `living.cap` then moves them in whole numbers: clouds drift,
the sea is worked out row by row and mirrors what stands above it, the ships roll at anchor and the
lamps glow. The schooner is Derwent Hunter and the ketch Rhona H, from the tall ships in PR #1377.

To draw the parts again, put `harbour-scene/plates.cap` in `research/keel-twin` on that pull request's branch and
build it with that directory's files. Run it as `plates WHAT LIGHT SCALE SAMPLES STRIP STRIPS` for
each WHAT from 0 to 3, join the strips as `WHAT-LIGHT.png`, and run `harbour-scene/pack.py`. A set of four
takes about ten minutes on four cores. `living/N-print.webp` are small stills of the result.

On a program that draws into one area, such as Schooner's first desktop, `living_all(l, out, t)`
draws everything at one dot to a point. `pack.py … coarse` makes smaller pictures for it.

## Limits

- Aldis here is a picture of the program, not the program: it has no keys, no network and none of
  `lib/aldis`. Its portraits are the sample pictures in `assets/branding/Aldis-Tableau.png`, cut out by
  `web/faces.py`. Checking a contact's number is a design; `research/aldis` has not built it yet.
- On the page the browser stacks the layers and adds the windows' shadows, the pointer's highlight
  and the ring round what the keyboard is on. It also reads the person's own picture, since Shroud
  has no decoder; Capstan sees a small copy. In Schooner that picture would come through the
  trusted picker and be checked first.
- `web/capstan_rt.h` is a stand-in for the Capstan runtime and carries none of its assurance.
- Mainmast's sites stand in for a network. Each tab's page is worked on by a fresh copy of the
  WebAssembly module, thrown away with the page, so a page that stops its copy stops only its tab.
  That stands in for a Schooner process and is no evidence about one. The copy also holds the desktop's
  code, unused, and all copies take turns: a slow page still holds up the window. Limits of
  what it can draw: `lib/mainmast/README.md`.
- Windows can be moved but not resized. There is no sign-in, settings or notices.
- Two programs the system doesn't know, with the same first letter, would have the same flag. That is not designed yet.
- Not in the test suite.
