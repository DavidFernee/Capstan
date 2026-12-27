# Harbour at dusk: a pilot that works

Schooner's home screen, its files and five small programs, to try by hand. Capstan draws every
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
- **Anchor**, Capstan's own editor, with one small program in it. Press some lines, say what should
  change and ask. Capstan AI is on from the start. Claude and ChatGPT are off, and only the person can
  turn one on, on Schooner's own sheet. What would go to either is shown on another sheet, every word,
  and goes only when the person presses Send. An answer is a suggested change, shown in the code, to
  accept or discard; Undo puts it back. **No assistant is connected:** the answers are samples, the
  same whatever is asked, nothing is sent and no key is asked for.
- **Change the picture:** four harbours, one that follows the hour, or any picture of your own.
  The clock turns dark over a light picture.

## What is where

| File | What it does |
|---|---|
| `desk.cap` | What is there and what a press does. The rules about who holds what are only here |
| `harbour.cap`, `brush.cap` | The four harbours, worked out in whole numbers, once: `harbour(which, w, h, unit)` |
| `screen.cap` | Colours, photographs, buttons, and the band the system draws over a window |
| `home.cap`, `lockers.cap`, `programs.cap`, `aldis.cap`, `sheets.cap` | The screens |
| `talk.cap` | What Aldis knows and does: people, messages, the call and the thing being sent |
| `anchor_rules.cap` | What Anchor knows and does. Which assistants may be asked, and what may be sent, is in `lib/mate/helpers.cap`, which has tests |
| `anchor.cap` | Anchor's window, and Schooner's three sheets about assistants |
| `host.cap` | Everything whoever shows the screens may call |
| `web/` | The page, and nothing else: no `.cap` file outside it knows there is one |

## Running it somewhere else

`host.cap` is the whole boundary. It gives layers from back to front; each is drawn when asked
into one shared area as rows from the top left, `0xAARRGGBB`, colour multiplied by alpha. It reads
no file and no clock: fonts and Aldis's sample faces come as bytes (without faces it draws initials) and the time is
told to it. Call `later` about ten times a second while it answers true: something is being sent or asked. `add_code_font`
gives Anchor letters of one width; without it the code is drawn in the ordinary ones. For a screen of one pixel to a
point, build with a file that says `DOTS = 1` in place of `../dots.cap`.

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
- A program flies the first letter of its name that no program already there has: Aldis has A, so Anchor
  has N. What happens when every letter is taken is not designed yet.
- Anchor can't be typed in, and can't check or run anything: Schooner has no compiler yet.
- Not in the test suite.
