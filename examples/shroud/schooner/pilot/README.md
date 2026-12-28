# Harbour at dusk: a pilot that works

Schooner's home screen, its files and five small programs, to try by hand. Capstan draws every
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
- **Signing in at a level** (press the level on the rail, or "Sign in at another level" in the menu; a mock-up, nothing is
  checked). Only things up to that level are listed, found, counted or offered, each with its own level. Nothing ever says
  that there are others: the desk of the lower sign-in doesn't hold them, so no window could show them. The space shown is
  this level's own fixed share. From above, lower things are read and never changed. The levels offered are the same for
  everybody, and one answer covers every level that can't be had. A higher sign-in is a desk of its own (`sign_in` in
  `host.cap`), and leaving it closes what was opened there. After either, `sitting()` changes, and whoever shows the screens
  must forget every picture it kept. The rules are in `docs/schooner/RFC-schooner-file-visibility.md` (pull request #1477).
  Our own choices here: only My things, Drafting and Photographs run at PROTECTED, there are no cards there, and the
  lowest level isn't in the pilot. `levels_test.sh` compares two computers that differ only in what lies above.
- **Take back** what a program holds, and see the program lose it at once.
- **Give one thing** to a program that asks, on the system's own sheet. What Letters and
  Photographs are given ends when they close.
- **Aldis**, as drawn in `demos/aldis/Aldis.cap`: conversations, contacts, calls, files, identity and
  settings. Type and send a message. A call starts with sound only and the camera waits for its own
  press; the rail says whether Aldis can hear or see you, and its Stop ends both. Sending a thing
  goes through the system's sheet, and stopping part way takes it back. Someone is ticked only once
  the person has compared their number. Nobody answers, and the numbers are invented.
- **Tall ship fact of the day:** under the date, a different one for each day of the month. Pressing it opens the page it
  comes from; its x, or "Hide the ship fact" in the menu, puts it away until the menu brings it back. The facts are in
  `facts.cap`, each checked against its page, on a site from Mainmast's trusted list. The core never opens anything: action 46
  asks whoever shows the screens to open `fact_source()`. Here that is the person's own browser; in Schooner, Mainmast.
- **Trusted people only:** an invitation is the only way into Aldis. Contacts, "Add someone" makes one: a square code or six
  words, for one person, which works once and ends in 7 days. Open ones can be taken back. When one is used, six words are
  compared before the person is ticked. There is no search and no request, and a stranger who tries shows nowhere. No setting
  turns this off. Letters go by Aldis, so it holds there too; ordinary email isn't here. All of it is drawn, not real: the
  codes hold nothing, and "Try: use it" stands in for Carol. The real design is the Aldis thread's.
- **Carry on:** three cards on the home screen. Point at one, or reach it with the keyboard, and an x comes up just
  outside its left corner, and stays 1.2 seconds after the pointer has gone; on a phone it is always there, inside the card. It takes the card off the home screen and touches nothing else, and
  opening the thing again brings it back. The row is a widget: "Turn cards off", above its right end, or the same line
  in the menu, takes all of it away until it is turned on in the menu. A phone has only the menu's line.
- **Anchor**, Capstan's own editor, with a small project of five files in it. Type, and Capstan's own compiler
  checks every file after each pause and marks what is wrong in the code. "Mend" makes the change the compiler names. There
  are tabs, an outline, completion with what each function takes and is for, find and replace, find in every file, go to where a name is made or used, rename, tidy,
  undo, a box that finds any file, name, line or command (Ctrl K), and a layout for a phone.
  **What is untrusted** is marked where the compiler says a name or a call holds something from outside the program: broken
  lines under it, or a whole line, a shield and "Made safe by Capstan" where the compiler puts in `escape_log()` itself.
  This needs a `tools/lsp.cap` that answers `textDocument/semanticTokens/full`; with an older one nothing is marked.
  **The designer** (Design, at the end of the tabs, or F4) shows a screen as it will look, beside its code. Shroud draws it, from what
  `lib/anchor/design.cap` reads in the code: a function that answers a `View`, made from Shroud's constructors, chained or line by
  line. Parts are added, pulled to another place, set, and taken out there, on a phone or a window, light or dark. Each of those
  is a small change to the code, which is the only copy there is, so it can be undone, and typing in the code changes the picture. Nothing
  of the program is run. What only the program knows shows as its code, and stays as it is. A part that calls a function
  can't be moved there, as that could change what the program does. Shroud's own check for screen readers runs on it all the while.
  **Its assistants:** Capstan AI is on from the start; Claude and ChatGPT are off, and only the person can turn one on, on
  Schooner's own sheet. What would go to either is shown on another sheet, every word, and goes only when the person
  presses Send. A suggestion is put to the compiler with all the files before it can be accepted, and one the compiler
  finds a new problem in can't be. What is accepted stays marked as an assistant's until somebody changes it or says they
  have read it. **Capstan AI and ChatGPT are not connected:** their answers are samples and say so. Claude really answers
  only on a page that its host lets ask Claude (`claude.use('sample')`); anywhere else it is a sample too.
- **Change picture**, in the menu: four harbours that move, a lighthouse keeper in the rain, one that follows the hour, or your own picture,
  GIF or video. "Keep it still" stops the movement, and it starts still for anyone whose computer is
  set to show less motion. The clock turns dark over a light picture.
- **Language:** Menu, then Language. English and German so far; see below.
- **Describe one:** a mock-up. Capstan AI can't draw yet; for now a few words choose from the
  pictures already here and how windy it is.

## Languages

There is one Schooner, and a language is a file of words beside it: `packs/de.txt` is German. A pack is data and never a
program. It holds sentences, the form of the date, 12 or 24 hours, and a decimal comma or point. `../words.cap` reads it
and refuses all of it if any line is wrong. What it says stays `Tainted`, so the compiler keeps it to being drawn.

It could still say the wrong thing, so **packs come only with the system**, never from a program or a download. The reader
also refuses a pack that leaves out a name put into a sentence, hides letters, or says two things alike that a person must
tell apart, such as "Read" and "Read and change" (`tell_apart`).

- **Only Schooner's own words change.** Names, things, letters, messages, code and the assistants' sample answers stay as they
  are, and so does the marking `OFFICIAL: Sensitive`.
- **In the code**, write the sentence in plain English: `s.p.say("Not now", ...)` looks it up. With a name in it, write
  `s.one("Close {0}", name)`, never the pieces, because another language puts them in another order. What is already said,
  or is a person's own, goes to the forms that look nothing up: `saying`, `prosing`, `fitting`, `buttoning`, `ringing`,
  `spotting`. A name from `program_name()` is what the code decides by, so translate it only where it is drawn.
- **To add or change a sentence**, put it in every pack, or in `packs/left.txt` if it stays as it is. `words_test.sh`
  fails until it is in one of them. It also checks that the fonts have every letter.
- **To add a language**, copy `packs/de.txt` to a name of two letters, say everything again, and look at every screen on a
  desktop and a phone. Up to 12 fit. The fonts hold the letters of western Europe; for others add them in `../fonts/subset.py`.
- **For a display:** `add_language`, `speak` and `speaking` in `host.cap`. The page starts in the language in its address
  (`#de`), or else the one chosen last, or else the browser's own.

The German is by Claude and **no German speaker has read it yet**. It says "Sie". Not done: languages written from right to left, words that
change with a number ("1 Tag", "2 Tage"; German has none of these on a screen now), a keyboard layout to choose, and
sorting by name, since nothing here is sorted by name.

## What is where

| File | What it does |
|---|---|
| `desk.cap` | What is there and what a press does. The rules about who holds what are only here |
| `menu.cap`, `signals.cap` | The menu: its rules, and how it looks. A press counts only if the menu is offering it at that moment. `menu_test.sh` checks the rules |
| `../icons.cap` | Our 30 small icons, drawn from points |
| `../words.cap`, `packs/` | Languages: the reader of a pack, and the packs. `words_test.sh` checks both |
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
| `anchor_rules.cap` | What Anchor knows and does. Which assistants may be asked, and what may be sent, is in `lib/mate/helpers.cap`, which has tests. The editing itself is in `lib/anchor/`, tested in `tests/anchor-editor/` |
| `anchor_sample.cap` | The sample project and the sample answers |
| `studio.cap` | Anchor's designer: what a press or a pull does to the code, and the picture. The reading and changing of code is `lib/anchor/design.cap`, tested in `tests/anchor-editor/` |
| `anchor.cap` | Anchor's window, and Schooner's three sheets about assistants |
| `host.cap` | Everything whoever shows the screens may call |
| `web/anchor.js`, `web/compiler.c`, `web/compiler_rt.h` | Keys and presses for the code, and Capstan's language server and formatter, unchanged, built for a page |
| `web/` | The page, and nothing else: no `.cap` file outside it knows there is one |

## Quick on poor hardware

Every press should show something within 50 milliseconds, bring back a window seen before within 100, and fill one never
drawn within 250, on one core about six times slower than a cloud machine's and with no graphics chip. How it is done:

- Only what a press changed is marked as changed, and what a closed window looked like is kept. A window that only
  comes to the front has its band drawn and nothing else (`Layer.band`). A letter typed in the menu, or a turn of the
  wheel there, marks only the rows it changes (`Layer.from` and `to`). `fresh_test.sh` presses at random and checks that
  nothing unmarked has changed, and that a layer drawn in strips is the same as one drawn at once. `fresh_test.sh sums`
  prints a sum of every picture: compare them before and after a change to how things are drawn.
- `../quick.cap` does Shroud's plain fills and letters a run of pixels at a time. The pixels are the same.
- The menu's marks and cards are drawn once and their pixels kept (`stamp` and `menu_card` in `signals.cap`), in room taken when the screen is
  opened. What lies outside the strip being drawn is skipped before its lines are worked out.
- `draw_part` draws a layer in strips, so that the next press is looked for in between, and `draw_frame` gives a window's
  frame at once.
- While nothing happens the page draws the windows nobody has opened yet, and `draw_ahead` readies the menu's letters.
- There are no fades, and the moving picture stops for a quarter of a second after each press.
- The page has two builds, one and two dots to a point, and a plain screen gets the first: a quarter of the pixels.

Measured in Chromium at 1440 by 860, slowed six times: on a plain screen windows open in 40 to 80 milliseconds and close
in 40 to 50, and the menu shows its frame in about 70 and is full in 120. The frame is a little over the limit. On a
fine screen with no graphics chip, windows open in about 190 and close in 110 to 140, and the menu takes about 600: over it. A letter typed in the
menu shows in 40 to 130 on a plain screen and 100 to 290 on a fine one, a little over there. Anchor opens in 160 the first
time and about 85 after that, and a letter typed in its code shows in 30 to 80; on a fine screen 270, 160 and 70 to 90.
With the designer open a press or a letter shows in 90 to 125 and all of the window in 95 to 205; on a fine screen 160 to 250 and 400 to 690: over it.

## Running it somewhere else

`host.cap` is the whole boundary. It gives layers from back to front; each is drawn when asked
into one shared area as rows from the top left, `0xAARRGGBB`, colour multiplied by alpha. It reads
no file and no clock: fonts and Aldis's sample faces come as bytes (without faces it draws initials) and the time is
told to it. Call `later` about ten times a second while it answers true: something is being sent or asked. `add_code_font`
gives Anchor letters of one width; without it the code is drawn in the ordinary ones. For a screen of one pixel to a
point, build with a file that says `DOTS = 1` in place of `../dots.cap`.

## The programs' marks and the icons

A program's mark is a porthole the system draws for the programs it knows: one brass rim, a colour of its own and one
plain sign (a sea chest, words, a sealed letter, a set square and pencil, a print, an anchor; Find has a glass, and a die and
a sail on a globe wait for the Game Library and Mainmast). It is chosen by the program's own signed name. Any other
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
- Windows can be moved but not resized. There is no sign-in, settings or notices.
- Without its picture, a program flies the first letter of its name that no program already there has:
  Aldis has A, so Anchor has N. What happens when every letter is taken is not designed yet.
- Anchor's compiler runs on the page, in a worker, not in Schooner, which has none yet. Nothing is saved, and a program
  or a test can't be run. It finds names by how they are spelled, not by what the compiler knows of them, so a rename is
  put to the compiler before it is made. The designer reads Shroud's constructors by their names too, because there is no
  syntax contract of the compiler's yet; it can't preview states, copy a part or show a component of a program's own. One caret, no folding, no debugger, no history of versions.
- `web/compiler_rt.h` stands in for the runtime under the compiler on the page, like `web/capstan_rt.h`.
- Not in the test suite.
