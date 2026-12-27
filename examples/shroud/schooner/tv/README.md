# Schooner on a television

A working mock-up of the smart TV menus, driven by a remote with twelve buttons and no letters. Schooner has no display, tuner or
remote yet, so this is a design to try, not a part of the system. Every channel, film, program and person is invented.

`sh web/build.sh` makes `build/schooner-tv.html`, one page with a remote beside the screen. `sh build.sh OUT` draws stills of the
screens. `sh check.sh` presses buttons 48,000 times at random and checks the rules below. All need `make build/capstanc`; the page
needs `pip install ziglang`, and the stills need Pillow. None of this is in the test suite.

## The screens

Home, the [Game Library](../games/README.md) and a page for each game, TV guide, asking Mate, what Mate remembers, playing, a broadcaster's program, the other programs, the panel for sound, picture and subtitles, find, plugged-in boxes, settings, who can see and hear, a
program's own screen, a video call, the question before a program gets the camera, signing in, and off.

`tv.cap` holds what each button does and draws nothing. `mate.cap` is asking for something to watch. `screens.cap` draws. `stock.cap` is what is on. `art.cap` is the flat
pictures, and `marks.cap` the signs and the flags the desktop did not need. The harbour, the pens, the fonts and the first flags are
the desktop pilot's own (`../pilot`, `../kit.cap`, `../flags.cap`), and so is the browser stand-in for the runtime, which carries
none of Capstan's assurance.

## The rules it keeps

- **One button is the system's.** The gold button is the secure attention key of the
  [session RFC](../../../../docs/schooner/RFC-schooner-session.md), section 3. No program receives it.
- **A program cannot put up a question.** Asking for the camera only makes the rail say that something is waiting. The question comes
  up when the person presses the gold button, opens on No, and is the only thing that can say yes. A copy drawn by a program is
  worth nothing: no button pressed on it reaches the system, and there is nothing to type.
- **Talk is the system's too.** The microphone is on while the button is held, for twenty seconds at most. No word wakes it, no
  program receives it, and nothing said can answer one of Schooner's questions.
- **The rail is on every screen but a film's.** A film fills the screen, and the rail comes back over it as soon as anything is
  watching, listening or asking.
- **Settings has no unsafe choice.** What is always on is listed beside it, with no switch.
- **Each thing on the home screen says why it is there.** There is no advertising in the design and no kind of card for it.
- **A plugged-in box sends picture and sound in** and gets no answer to anything else, including pressing the television's buttons.
- **Signing in** follows the sign-in design: a square code for the phone, or a fingerprint key; never a password, code or PIN. With nobody signed in there are
  broadcast channels and nothing else, which David decided on 27 December 2026 (PH-D3 of the phone sign-in design).
- **A game opens only on OK, on its own page, with somebody signed in.**

These are what the mock-up does and what the design asks for. Nothing here enforces them in a real system.

## Asking for something to watch

The person holds Talk and says what they feel like, or what they like in general. The answer is a list: why each thing is there,
where it is, what it costs, and which services could not be searched. This follows the
[agents RFC](../../../../docs/schooner/RFC-schooner-agents.md), where the agent is called Mate; Capstan AI would be the model in it.

**Capstan AI can't follow speech or do this yet.** `mate.cap` looks for words from a short list, and the page takes typing, never the
microphone. The design is what surrounds the model:

- **Lists come to the television; questions don't leave it.** Each service sends the list of what it has. Matching happens here, so no
  service learns what was asked for or what the person likes. This needs a speech model and a language model small enough for a
  television, which nobody has shown for Capstan AI.
- **It can only put up a list.** Watching takes a press of OK. It can't buy, join, or answer a question.
- **It remembers only what it was told, after a yes, and at most six things,** so all of it fits on one screen. It never learns from
  what was watched.
- **It works only for whoever is signed in** (AG-D3: instructions come from the person, and only from them).

The cost of having no waking word is that the remote has to be in somebody's hand.

### What could really be searched, in Australia (looked up 27 December 2026)

This is a reading of public pages, not legal advice, and nobody has been asked.

| Where | Can Schooner search it? |
|---|---|
| Broadcast channels | Yes, by design. The guide is sent over the air: [at least seven days, free](https://acma.gov.au/electronic-program-guides), and [eight in the broadcasters' own practice](https://www.freetv.com.au/wp-content/uploads/2019/08/OP-58-Implementation-Guide-for-DVB-EIT-Schedule-Information-Issue-3-December-2014.pdf). |
| ABC iview, SBS On Demand, 7plus, 9Now, 10 | Likely, by asking. All are [in Apple's television search in Australia](https://support.apple.com/en-au/106342). SBS [bars deep links without its consent](https://sbs.com.au/terms). |
| Stan, Binge, Paramount+, Prime Video, Disney+ | Only by agreement. All are in the same Apple list, so they do supply other companies' televisions. Disney+ [bars automated reading and AI use](https://www.disneyplus.com/welcome/subscriber-agreement). |
| Netflix | Hardest. It [bars robots, data gathering and AI use](https://help.netflix.com/legal/termsofuse); Apple's list has only "Netflix Originals", and Netflix said wider support in 2025 was [a mistake](https://9to5mac.com/2025/02/14/netflix-confirms-it-didnt-mean-to-support-that-apple-tv-feature-everyone-has-wanted-for-years/). |
| One supplier for many services | JustWatch sells this [under contract](https://apis.justwatch.com/docs/api). Its documented links go to its own pages, not into each service. |

Each service would also have to make a program for Schooner before anything of its could play. The terms of Stan, Binge, Paramount+,
Prime Video, ABC iview, 7plus, 9Now and 10 were not read.

## The home screen and Australian law

Televisions made and supplied in Australia since 10 January 2026 must, says
[the regulator's guidance](https://www.acma.gov.au/sites/default/files/2025-08/Minimum%20prominence%20requirements%20for%20a%20primary%20user%20interface_Guidance%20for%20manufacturers.pdf),
show ABC iview, SBS On Demand, 7plus, 9Now and 10 on the first screen with nothing to scroll or open, in the same area as other
streaming services and at a similar size, with one way in to broadcast television and channels in number order. The shelf is laid out
for that, with five invented broadcasters. Whether it would pass has not been checked by anybody.

## For reading across a room

Laid out at 1440 by 810 points inside a margin of 60, with no words under 18 points, which is 24 pixels on a 1080-line screen. Gold marks the one thing the remote is
on, by an outline or a filled shape as well as by colour. Every screen also gives the words to read aloud for whatever that is.

## Not designed yet

Several people signed in at once, children, talking hands-free, recording, adding a program, other languages, larger
words, and how a remote is paired so that another one can't be used in its place.
