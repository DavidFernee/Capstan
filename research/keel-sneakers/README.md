# Keel sneakers

Fourteen types of sneaker, five of them for basketball and all our own designs, on the feet of Keel's shared people, and the squeak each one makes on a court. The squeak is worked out from the rubber, the tread, the foam and the
floor. No recording is in the sound. Clips of real courts were played in a browser and
measured, to compare with; nothing of them was kept.

    research/keel-sneakers/check.sh                 after `make native`: 86 checks, about a minute
    build/portrait WHICH TURN BEND WIDE SAMPLES     a picture of one shoe
    build/worn WHICH POSE WIDE SAMPLES              a picture of one on a person's feet
    build/squeaks WHICH SPEED FLOOR HALL            one landing slide, as pascals, 48,000 a second
    research/keel-sneakers/web/make.sh OUT          the bank of sounds a game plays: about twenty minutes on four cores

## Using it

- **Sound:** `squeak(tread_under(COURT_HIGH), swept_court(), seed)`, then `run` for each thousandth of a second of a slide, `skid` for a foot that lands and stops itself, or `slips` for a foot that holds until the body asks too much of the floor (`$SQUEAK`).
  `in_hall` adds the echo of a sports hall (`$HALL`).
- **Shoe:** `puts_on(athlete, sneaker(COURT_HIGH), floor)` after the pose is set and before `enter` (`$SHOES` and `lib/on_feet.cap`, after keel-athletes' `$PHOTO`). The people's own code is unchanged.
- A person and the shoes together are close to the compiler's limit of 250,000 nodes: `$WORN` in `sources.sh` is a list that fits. A whole match and the shoes do not fit in one program yet.
- **In a game's page:** `web/shoes.js` with `shoes.mp3`, `shoes.json` and `hall.mp3` from `web/make.sh`. Give it each person's hips and ankles once a picture and it makes the footfalls, squeaks and pivots
  itself, the five basketball shoes and the netball one each with their own; the top of the file says how. The squeak takes some hundreds of times as long to work out as to hear, which is why the bank is made beforehand.

## How the squeak comes about

Each ridge of the tread is a sheet of rubber cut into small squares that stretch, shear and lose some of what bends them. The floor pushes on what touches it, never pulls, and rubs less the faster
the rubber goes, except that rubber which hardly moves creeps and does not stick. Nothing says when a ridge sticks, slips or lifts, or what the pitch is. Bands of quicker slip run along the ridge,
one after another at regular times, and the front and back edges of the tread shake with them and push the air: that is the squeak. Djellouli and others filmed the like under a basketball shoe
([Nature 650, 891, 2026](https://doi.org/10.1038/s41586-026-10132-3)). In their films the rubber opens all
along its length; **ours slips all along but lifts only near one end**, so the likeness is not complete.

| Published | Here |
|---|---|
| Pitch goes with one over the height of the rubber ([Physics Today](https://physicstoday.aip.org/quick-study/a-peek-into-the-physics-of-squeaky-sneakers)) | Rubber 4 to 8 mm high: height times pitch stays between 11,900 and 14,600 |
| Pitch hardly depends on speed | From 2 to 3.5 m/s, rubber 7 mm high squeaks at 1,780 to 1,840 |
| A real basketball shoe: about 4,800 pulses a second, the same as its pitch ([Science News](https://www.sciencenews.org/article/basketball-sneakers-squeak-physics)) | Court high: 5,100 in a steady slide at 2.5 m/s. Its rubber, 3.5 mm, lies in the published range of thickness (4.1 on average, 3.5 on one shoe: [RunRepeat](https://runrepeat.com/guides/best-outdoor-basketball-shoes)) but **was picked for its steady notes**, so this is not a prediction |
| Court shoes on polyurethane grip by 0.95 when sliding; about 0.8 is enough for athletes ([study](https://ojs.ub.uni-konstanz.de/cpa/article/view/1672/1574)) | 0.69. The grip's fall with speed was put in, so this is a check of range only |
| Ridges give a clear note, flat rubber a broad noise | Ridges give a clear note. **Flat soles were not compared** |

### Beside real courts

**David listened to an earlier version on 26 December 2026 and said the squeaks "have a long way to go".** One of ours was then laid beside single real ones, as pictures of the sound, a few thousandths of a second at a
time. The real ones are a click, then within 10 to 30 ms one steady note that is at full strength in 2 to 5 ms, holds its pitch or falls by some tenth, swells and sinks a few times, has clean overtones at twice and three times the
pitch, stops, and rings on in the hall for over a second. Ours jumped between notes and slowed into a croak. What was wrong, and what mended it:

| Fault | Cause |
|---|---|
| A hundred times too weak in power, and turned up by a set amount | Only the air drawn in under the tread was counted. Its front and back edges are far better at pushing air (`squeak.cap`, THE EDGES). Nothing is turned up now |
| A croak at the end | Rubber that is almost still was made to stick. It creeps, and grips less |
| Jumps between notes | The grip took 0.05 mm of sliding to change; 0.01 mm gives steady notes |
| Too perfect, like a beep | The floor was the same everywhere, and all of the sole sang as one. The grip now differs by up to 15 in 100 from spot to spot, and two parts of the sole sing slightly apart |
| Too dry | The hall rang for 0.9 s and all pitches alike. Now some 1.6 s, and the high notes die first, in the air |
| Footfalls hard and bright | The sole was taken as a few dozen big pieces. Now as spots of 3 mm, with the air creeping out from under them |

**A third version, the same day: "The squeaks still need work."** It had been matched on pitch and length, but not on how clearly a squeak stands out. 76 clean squeaks from four clips of play were then measured in a
browser, and ours by the same sums:

| Fault | Cause |
|---|---|
| Drowned in its own echo: 9 dB clear of what came just before, real ones 36 | An ear 8 m off hears more hall than shoe. Courts are heard through microphones close to the floor, and the straight sound is now taken as from five times nearer (`web/shoes.js`, CLOSER) |
| Sustained, like beeps: up to 100 ms | A foot had 30 kg to stop, now 20; pivots took up to 140 ms, now 30 to 90 |
| Third overtone some 15 dB too strong, which sounds electronic | An edge 95 mm wide is not heard all at once (`squeak.cap`, THE EDGES) |
| All equally loud, over a patter of footfalls | Each squeak now comes from all or part of the sole; running steps are set down more softly |

**A fourth, the same evening: "The sounds still need a bit of work."** Footfalls without squeaks were then measured by themselves, and the roughness inside a squeak.

| Fault | Cause |
|---|---|
| Footfalls were bright clicks: 500 to 4,000 a second only 6 to 10 dB down, real ones 22 to 34 | The floor could not ring and the sole slapped down flat. Now the pad of the heel and the foam bring the foot to a stop, and boards bend between their battens (`steps.cap`, THE THUMP) |
| Squeaks too clean inside, by 8 dB | The floor had no grain. Now it has, every half millimetre (`squeak.cap`, THE GRAIN) |
| A little too long still | The floor has 15 kg to stop, and pivots take 20 to 70 ms |

Middle value of each, on 20 seconds of ten people moving in basketball shoes, real ones from four or five clips. **Nobody has yet listened to this version and said that it convinces.**

| Squeaks | Real | Third version | Fourth | Fifth |
|---|---|---|---|---|
| Strongest note, a second | 3,780, most from 2,200 to 5,100 | 2,820 | 2,740 | 3,810, from 2,400 to 5,860 |
| Within 10 dB of its loudest for | 10 to 13 ms | | 16 ms | 11 ms |
| The note, 24 ms before its loudest | -35 dB | -10 dB | -41 dB | -54 dB |
| 30 ms after | -19 dB | -7 dB | -13 dB | -12 dB |
| 60 ms after | -18 dB | -6 dB | -22 dB | -21 dB |
| Second overtone | -16 dB | -16 dB | -16 dB | -21 dB |
| Third | -30 dB | -15 dB | -19 dB | -22 dB |
| Rough noise between the note and its overtone | -14 to -17 dB | | -26 dB | -12 dB |
| Ripple in loudness | 2.1 to 2.4 dB | | 1.7 dB | 2.3 dB |
| Wobble in pitch, in 100 | 1.2 to 1.9 | | 1.0 | 1.9 |

| Footfalls, dB beside the whole, octaves from | 125 | 250 | 500 | 1,000 | 2,000 | 4,000 |
|---|---|---|---|---|---|---|
| Real, without squeaks | 0 | -18 | -22 | -28 | -32 | -34 |
| Fourth version | -7 | -6 | -6 | -7 | -10 | -14 |
| Fifth | -2 | -5 | -25 | -29 | -32 | -35 |

Still apart: the octave from 250 is too strong in the footfalls; the lower shoes' third overtone is a little strong.

**A fifth, the same evening: "there's a way to go".** David then said what was wrong: squeaks "don't happen that often", and when they do somebody is "changing position abruptly", or it is speed, "when they slide along the floor"; and to get
the force right from how fast they go and what the foot is doing. Until then a chance limit let a shoe go at two or three landings a second. Now three things decide, in this order:

1. **What the body asks.** Its hips slow, turn or set off by so many m/s2; that takes a share of its weight along the floor. An easy running step asks 0.2 to 0.5, a hard stop or turn in our drills 0.66 to 0.8. Measured: 0.53 to 0.77 of the load
   in a side cut and a shuffle ([forces](https://ojs.ub.uni-konstanz.de/cpa/article/view/300/257), [cuts](https://pmc.ncbi.nlm.nih.gov/articles/PMC5702506/)), and 0.74 give or take 0.20 at the worst moment of a cut (Shorten, ISB 2003).
2. **What the floor gives:** 0.785 of the load at most, from the rubber's own grip. Below that the shoe stands, silent.
3. **How far it slides:** what is left over drives the foot, the shin and half the thigh, some 8 kg, and the leg gives as it slides away (`squeak.cap`, `slips`). A hard step that asks 1.05 at its height slips under 4 cm at 0.5 m/s and is all but silent; one that asks 1.45 slides 8 cm at 1.6 m/s, some 40 dB louder.
   That a slow slide is silent was not put in. Nor was this: on a slicker floor the same slide hardly sounds at all.

**The sixth and seventh, 27 December, beside two real practices** (heard in a browser, counted by the same code; ours is 58 seconds of ten people in basketball shoes, moved as in our netball match, with different chances each run: three runs of the
sixth, six of the seventh, none of them among the runs it was set by):

| | Two real practices | Fifth | Sixth | Seventh |
|---|---|---|---|---|
| Clear squeaks a minute, 26 dB over the hall | 12.5 and 19.3 | 30 | 13 to 17 | 9 to 19 |
| Very loud ones, 32 dB over | 0 to 2.5 | 6 | 2 to 4 | 2 to 5 |
| Faint ones too, 20 dB over | 49 and 63 | 51 | 25 to 27 | 34 to 38 |
| How long one is heard, middle, ms | 25 and 32 | 42 | 45 to 50 | 27 to 42 |
| All together, 0 being a real practice | | 1.74 | 1.76 | 1.23, from 0.72 to 1.68 |

The sixth's squeaks lasted too long. Neither 5 kg behind the foot instead of 8 nor half the echo made them shorter; a leg twice as stiff, 20 kN/m, did (`squeak.cap`, LEG). A shoe then stops sooner and more softly, so the push is taken at its height, 15 in
100 above its average over a tenth of a second (`web/shoes.js`, PEAKS). Both numbers were picked because the sound then comes out like real play; neither was measured. Nearly all squeaks come from sharp turns and stops. Still apart: too few faint ones. Nobody has yet listened to it and said that it convinces.

Landing at 3 m/s with 15 kg behind the foot on a swept floor, each shoe stops itself in 55 to 58 thousandths of a second, over 103 to 109 mm. dB at 1 m, above 800 a second, in the loudest hundredth:

| | Strongest note, a second | dB | | Strongest note, a second | dB |
|---|---|---|---|---|---|
| Court high | 5,030 | 75 | Leather high | 2,470 | 83 |
| Court low | 4,560 | 76 | Guard low | 4,300 | 83 |
| Daily runner | 6,360 | 91 | Knit mid | 3,700 | 84 |
| Suede cupsole | 1,820, rough | 83 | Big high | 2,940 | 83 |
| Chunky | 2,040, rough | 81 | Baseline | 3,480, rough | 74 |

The canvas shoes, the slip on and the gum trainer give a rough scrape and no clear note. On a dusty floor Court high slides 153 mm and does not squeak.

## Supposed, not measured

- Every shoe's tread, hardness and foam (`lib/treads.cap`), and that rubber is 2.5 times as stiff at these pitches as when pulled slowly (hardness to stiffness is Gent, 1958).
- How the grip falls with speed (1.3 to 0.5), the dusty floor, the 0.01 mm of sliding it takes the grip to change, the 0.15 m/s at which creeping rubber has half its grip, how uneven the floor is, and the 0.01 mm gap the air creeps through.
- The push of a landing, 1,500 newtons in 30 thousandths of a second, and what the hall's walls give back.
- We found no published loudness of a squeak.
- How much of the leg slides with the foot in the game's sounds, 8 kg; the grain of the floor, its battens and the heel's pad; that a microphone hears a shoe as from five times nearer and with the bass turned down, how much of a sole squeaks, how much a step's load differs from the last one's, how quick a pivot must be to squeak, and the hall's quiet rush (`web/shoes.js`); that a sliding foot's push falls by 20 kN for each metre and is at its height 15 in 100 above what the hips show; the floor's weight and bounce (`lib/steps.cap`).

## Not there yet

- The floor's own ringing beyond what `lib/steps.cap` has, the sides of the shoe shaking, and ridges that bend sideways.
- The people's skeleton has no toe joint: the shoe bends, the toes inside do not.
- On a person the shoe's cloths and leathers show as plain colours; the weaves are in `lib/shelf.cap`, for shoes by themselves.
- Pictures were judged by eye, not against photographs of shoes. The uppers still look a little soft beside leather pulled over a last.
- Creases, scuffed foam and worn treads are drawn the same on every pair.
- Netball and basketball have been handed `web/shoes.js`, and wait for David's word on the squeak before they play it.
