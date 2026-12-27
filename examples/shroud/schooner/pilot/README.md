# Harbour at dusk: a pilot that works

Schooner's home screen, its files and four small programs, to try by hand. Capstan draws every
screen with Shroud and decides everything that happens on them. `build.sh` makes one web page,
`build/schooner-pilot.html` (needs `make build/capstanc` and `pip install ziglang pillow`).

Everything on the invented computer is made up, and nothing is really sent, heard or stored.

## What can be done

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
- **Games:** the [Game Library](../games/README.md), a wall of covers and a page for each. Nothing of
  the person's can be given to it. A game opens its web page for now.
- **Change the picture:** four harbours that move, one that follows the hour, or your own picture,
  GIF or video. "Keep it still" stops the movement, and it starts still for anyone whose computer is
  set to show less motion. The clock turns dark over a light picture.
- **Describe one:** a mock-up. Capstan AI can't draw yet; for now a few words choose from the
  harbours already here and how windy it is.

## What is where

| File | What it does |
|---|---|
| `desk.cap` | What is there and what a press does. The rules about who holds what are only here |
| `living.cap`, [`BACKGROUNDS.md`](BACKGROUNDS.md) | The moving picture, and the format anyone's background is written in: data that can draw and do nothing else. `living_test.sh` checks it |
| `living/`, `harbour-scene/` | The four harbours as that format, and how Keel draws them |
| `harbour.cap`, `brush.cap` | The first still harbours, `harbour(which, w, h, unit)`, now used only for small prints |
| `screen.cap` | Colours, photographs, buttons, and the band the system draws over a window |
| `home.cap`, `lockers.cap`, `programs.cap`, `games.cap`, `aldis.cap`, `sheets.cap` | The screens |
| `talk.cap` | What Aldis knows and does: people, messages, the call and the thing being sent |
| `host.cap` | Everything whoever shows the screens may call |
| `web/` | The page, and nothing else: no `.cap` file outside it knows there is one |

## Running it somewhere else

`host.cap` is the whole boundary. It gives layers from back to front; each is drawn when asked
into one shared area as rows from the top left, `0xAARRGGBB`, colour multiplied by alpha. It reads
no file and no clock: fonts and Aldis's sample faces come as bytes (without faces it draws initials) and the time is
told to it. Call `later` about ten times a second while it answers true: something is being sent. For the games' covers,
call `show_covers` with the sheet's pixels; `page_wanted` says which game's page to open. For a screen of one pixel to a
point, build with a file that says `DOTS = 1` in place of `../dots.cap`.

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
- Windows can be moved but not resized. There is no sign-in, settings or notices.
- Two programs with the same first letter would have the same flag. That is not designed yet.
- Not in the test suite.
