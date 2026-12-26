# Keel concert

An orchestra of 66 playing in Hamer Hall, Melbourne. An early version. The hall comes from its published plan, every player's hands from
simulated hands that really press strings, keys and sticks, and the sound from simulated instruments in the hall's own echo. No recording is used
anywhere. The players are invented adults, and the tune is Beethoven's (*Ode to Joy*, 1824), long out of copyright.

## What is worked out, and what is only drawn

| Part | How it is made |
|---|---|
| The hall | `research/keel-twin/theatres/hamer.cap`: platform, seat count, reflectors and overall size as published; heights between levels, and the count and places of lamps, are supposed. The rock bands and lamps are of our own drawing, on purpose |
| Hands | `research/keel-hands`: a pair of simulated hands, moved by tendons, for each of eleven kinds of instrument. `lib/playing.cap` writes down where every finger joint, wrist, bow and stick was, 25 times a second, and how hard the hardest finger pressed |
| Instruments | `lib/instruments.cap`: the violin, clarinet, flute, trumpet, drums and bow are keel-hands'. The viola, cello and double bass are that violin drawn out to their own string lengths, widths and bridge heights (about 87 mm on the cello and 159 on the bass, by eye, with no source looked for). The oboe, bassoon and horn are shaped here round the keys |
| Arms | `lib/seated.cap`: each player takes the instrument up in the way that brings both wrists to where the simulated hands were, with the wrists bent least and no wood in the ribs, legs or face. A cellist's knees open until they clear the cello, and an elbow rides with the bow so that no joint goes past where a body's stop. This is searched for and is not the work of muscles |
| Sleeves | `lib/sleeve.cap`: the arms of a black shirt, worked out as cloth: sewn to a clean armhole, started on a straight arm and bent with it, so that they stay on at the elbow |
| Players | Invented adults from the shared Keel people (`research/keel-athletes`), one for each seat and nobody drawn twice. Hair that is dyed, a pairing of colours that is real but rare, and one style that is not drawn well enough yet are passed over (`lib/dress.cap`). Whoever sits more than five metres from the camera is drawn from a lighter copy (`lib/light.cap`) |
| Conductor | Drawn from the four-beat pattern taught to beginners. **Not** physics |
| Breath and lips | Planned by the hands' library. **Not** the work of simulated lungs yet |
| Sound | `sound/orchestra_sound.cap`: `research/keel-physics`' violin and clarinet answer what the hands did. Only those two instruments, because David is still judging them. One violin is worked out for all 26 and one clarinet for the two, each a little late and wandering by lots, so it is one player many times over |
| Echo | `lib/echo.cap`: 60,000 rays of sound through the hall's plan. What the walls and seats take in was **fitted** to the measured echo, so the length of the echo is put in and not foretold; when and from where the first reflections arrive is not |

Each section shares one simulated player: 26 violinists' hands do the same thing, a few hundredths of a second apart.

## What is measured

`check.sh` plays nine seconds, about five minutes' work, and found on 26 December 2026:

- **In the right place.** Players of 1,580, 1,700, 1,760 and 1,900 mm reach all eleven instruments, and every finger joint is where the simulated
  hand had it to a tenth of a millimetre. No palm is inside out (every right one was, before this check).
- **With the right pressure.** The violin's fingers press with 1.9 N in the middle of their times, nine tenths of them under 4.5 N. In players it was
  measured at a little over 4.5 N at the peak of slow notes and 1.7 N in very fast ones ([Kinoshita and Obata, 2009](https://doi.org/10.1121/1.3139908)).
  The hardest single moment is 12.6 N, which is **too hard**: the simulated finger lands heavily. No published figures were looked for on the other ten.
- **Within what a body can do.** `check.sh FOLDER` also goes over the 66 who were made, through 34 seconds: no joint is more than 3 degrees past where joints stop
  (`research/keel-athletes/lib/limits.cap`), no arm or leg is deeper in another part than those shared rules let by, and no instrument is more than 20 mm inside its player.
- **Echo.** Every band from 125 Hz to 8 kHz fades within 8% of the measured hall (2.66 s at 125 Hz, 2.09 s at 1 kHz, with people in).

Known faults: the bassoon's hands miss two half-holed quavers (found by the hands' library); the bassoon's, oboe's and horn's bodies are shaped by eye; trousers and hair are coarse near by.

## Running it

After `make native`, `draw.sh NAME` builds each program. In one folder, which is started in each time:

    hands_play KIND 35400        eleven times, KIND 0 to 10
    shapes_made                  the instruments, chairs and stands
    players_made N               for each of the 66, 0 to 65; about four minutes each
    seat_found FROM TO           how those players hold their instruments, some ten seconds each; without it every picture works it out again
    seat_limits FROM TO          looks over the players made, FROM one number to before another
    concert VIEW MS SAMPLES WIDE TALL PEOPLE        one picture, concert.png; with FRAMES EVERY after it, that many pictures so many ms apart

The hall is read from tables that `research/keel-twin`'s `theatre_export` writes, under the names `regent-*.csv` that the swan's reader asks for. They are large and
are not kept here. `orchestra_sound MS` reads `violin-said-112.txt` and `clarinet-said-112.txt`, written by keel-hands' `violin_rows` and `wind_rows`.

## Sources

- Platform, lifts, reflectors and seats: [Arts Centre Melbourne, technical specifications, 2021](https://www.artscentremelbourne.com.au/-/media/acm/files/hire-our-spaces/plan-your-show/theatre-information-specifications/hamer-hall/acm-venue-tech-specs-hamer-hall-2021.ashx).
- Length, volume and echo: Gulsrud and Exton, ISRA 2010; Hough, *Acoustics Australia* 38(2), 2010. They were measured before the works that ended in 2012; no later measurement was found.
- What the works changed, in writing: [ARM Architecture](https://arm.studio/projects/hamer-hall), [Marshall Day](https://marshallday.com/projects/hamer-hall), [ArchitectureAU](https://architectureau.com/articles/hamer-hall/).
