# Schooner's home screen and files

David chose Horizon, the harbour at dusk, as the pilot on 27 December 2026. The working version is in
[`pilot/`](pilot/README.md), the television in [`tv/`](tv/README.md), and the games in
[`games/`](games/README.md). The three still directions it was chosen from are below.

## The three directions

Mockups, for choosing between. Still pictures: nothing in them can be pressed, and Schooner has no
display or file system yet. Every person, program state and file shown is invented.

Each is drawn by a Capstan program with Shroud's canvas, rasteriser and text, at 2880 by 1800
pixels. `build.sh OUT` draws all seven, after `make build/capstanc`; it needs Pillow only to lay
Shroud's PNG bands edge to edge.

| Direction | File | Home screen | Files |
|---|---|---|---|
| Horizon | `horizon.cap` | A harbour at dusk: what to carry on with, and a shelf of programs | A window of lockers and pictures; also the sheet that gives a program one file |
| Chart | `chart.cap` | Lockers are islands, running programs are lights, and a line joins each program to the locker holding what it has been given | One island, with things grouped by where they came from |
| Log | `log.cap` | Today's page of the ship's log, with one box to type in | A ledger; the open row shows the thing's history |

## What all three keep to

- **No paths and no folder tree to climb.** Names are local
  ([files RFC](../../../docs/schooner/RFC-schooner-files.md), section 2), so a screen shows a locker
  and what is in it.
- **Marking, checked kind and origin** are shown for every thing opened, because none can exist
  without them (section 3).
- **Who can open it** is a complete list with a way to take each grant back. There is no ambient
  access, so there is nothing to leave out.
- **Somewhere only the system draws** ([session RFC](../../../docs/schooner/RFC-schooner-session.md),
  sections 3 and 6): the dark rail, the chart's border and margin, or the ink band. Use of the
  microphone, camera or screen shows there.
- **Cheap to draw.** Flat fills, plain shapes and words; no blur and nothing that moves, since the
  first display will be a plain framebuffer drawn by the processor.

In Horizon a program's mark is the signal flag of its first letter, drawn by the system from the
name in its signed manifest, so a program cannot choose another's picture. Two programs with one
initial still need telling apart; that is not designed yet.

## Not covered

Sign-in, settings, phones and televisions, other window sizes, dark and light versions, keyboard
order and the accessibility tree. Positions are fixed for 1440 by 900 points.

The fonts are Figtree, Newsreader, Spectral and Barlow Semi Condensed, cut to Latin by
`fonts/subset.py`, each under the SIL Open Font License beside it.
