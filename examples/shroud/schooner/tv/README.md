# Schooner on a television

A working mock-up of the smart TV menus, driven by a remote with eleven buttons and no letters. Schooner has no display, tuner or
remote yet, so this is a design to try, not a part of the system. Every channel, film, program and person is invented.

`sh web/build.sh` makes `build/schooner-tv.html`, one page with a remote beside the screen. `sh build.sh OUT` draws stills of the
screens. `sh check.sh` presses buttons 48,000 times at random and checks the rules below. All need `make build/capstanc`; the page
needs `pip install ziglang`, and the stills need Pillow. None of this is in the test suite.

## The screens

Home, the [Game Library](../games/README.md) and a page for each game, TV guide, playing, the panel for sound, picture and subtitles, find, plugged-in boxes, settings, who can see and hear, a
program's own screen, a video call, the question before a program gets the camera, signing in, and off.

`tv.cap` holds what each button does and draws nothing. `screens.cap` draws. `stock.cap` is what is on. `art.cap` is the flat
pictures, and `marks.cap` the signs and the flags the desktop did not need. The harbour, the pens, the fonts and the first flags are
the desktop pilot's own (`../pilot`, `../kit.cap`, `../flags.cap`), and so is the browser stand-in for the runtime, which carries
none of Capstan's assurance.

## The rules it keeps

- **One button is the system's.** The gold button is the secure attention key of the
  [session RFC](../../../../docs/schooner/RFC-schooner-session.md), section 3. No program receives it.
- **A program cannot put up a question.** Asking for the camera only makes the rail say that something is waiting. The question comes
  up when the person presses the gold button, opens on No, and is the only thing that can say yes. A copy drawn by a program is
  worth nothing: no button pressed on it reaches the system, and there is nothing to type.
- **The rail is on every screen but a film's.** A film fills the screen, and the rail comes back over it as soon as anything is
  watching, listening or asking.
- **Settings has no unsafe choice.** What is always on is listed beside it, with no switch.
- **Each thing on the home screen says why it is there.** There is no advertising in the design and no kind of card for it.
- **A plugged-in box sends picture and sound in** and gets no answer to anything else, including pressing the television's buttons.
- **Signing in** follows the sign-in design: a square code for the phone, or a fingerprint key; never a password, code or PIN.
- **A game opens only on OK, on its own page, with somebody signed in.**

These are what the mock-up does and what the design asks for. Nothing here enforces them in a real system.

## For reading across a room

Laid out at 1440 by 810 points inside a margin of 60, with no words under 18 points, which is 24 pixels on a 1080-line screen. Gold marks the one thing the remote is
on, by an outline or a filled shape as well as by colour. Every screen also gives the words to read aloud for whatever that is.

## Not designed yet

Whether broadcast channels should show with nobody signed in (they do here, as a proposal), several people signed in at once,
children, speaking to the television, recording, adding a program, other languages, larger
words, and how a remote is paired so that another one can't be used in its place.
