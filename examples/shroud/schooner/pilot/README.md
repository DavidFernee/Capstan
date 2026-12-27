# Harbour at dusk: a pilot that works

Schooner's home screen, its files and four small programs, to try by hand. Capstan draws every
screen with Shroud and decides everything that happens on them. `build.sh` makes one web page,
`build/schooner-pilot.html` (needs `make build/capstanc` and `pip install ziglang`).

Everything on the invented computer is made up, and nothing is really sent, heard or stored.

## What can be done

- **My things:** lockers, where things came from, finding by name, pictures or a list. Each thing
  shows who can open it, its marking, its checked kind and its history.
- **Take back** what a program holds, and see the program lose it at once.
- **Give one thing** to a program that asks, on the system's own sheet. What Letters and
  Photographs are given ends when they close.
- **Call** in Aldis: the rail says it can hear you, and has the button that stops it.
- **Change the picture:** four harbours, one that follows the hour, or any picture of your own.
  The clock turns dark over a light picture.

## What is where

| File | What it does |
|---|---|
| `desk.cap` | What is there and what a press does. The rules about who holds what are only here |
| `harbour.cap`, `brush.cap` | The four harbours, worked out in whole numbers, once: `harbour(which, w, h, unit)` |
| `screen.cap` | Colours, photographs, buttons, and the band the system draws over a window |
| `home.cap`, `lockers.cap`, `programs.cap`, `sheets.cap` | The screens |
| `host.cap` | Everything whoever shows the screens may call |
| `web/` | The page, and nothing else: no `.cap` file outside it knows there is one |

## Running it somewhere else

`host.cap` is the whole boundary. It gives layers from back to front; each is drawn when asked
into one shared area as rows from the top left, `0xAARRGGBB`, colour multiplied by alpha. It reads
no file and no clock: fonts come as bytes and the time is told to it. For a screen of one pixel to a
point, build with a file that says `DOTS = 1` in place of `../dots.cap`.

## Limits

- On the page the browser stacks the layers and adds the windows' shadows, the pointer's highlight
  and the ring round what the keyboard is on. It also reads the person's own picture, since Shroud
  has no decoder; Capstan sees a small copy. In Schooner that picture would come through the
  trusted picker and be checked first.
- `web/capstan_rt.h` is a stand-in for the Capstan runtime and carries none of its assurance.
- Windows can be moved but not resized. There is no sign-in, settings or notices.
- Two programs with the same first letter would have the same flag. That is not designed yet.
- Not in the test suite.
