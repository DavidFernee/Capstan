# Keel sneakers

Fourteen types of sneaker, five of them for basketball and all our own designs, on the feet of Keel's shared people, and the squeak each one makes on a court. The squeak is worked out from the rubber, the tread, the foam and the
floor. No recording is in the sound. Clips of real courts were listened to and
measured, to compare with; nothing of them was kept.

    research/keel-sneakers/check.sh                 after `make native`: 78 checks, under a minute
    build/portrait WHICH TURN BEND WIDE SAMPLES     a picture of one shoe
    build/worn WHICH POSE WIDE SAMPLES              a picture of one on a person's feet
    build/squeaks WHICH SPEED FLOOR HALL            one landing slide, as pascals, 48,000 a second
    research/keel-sneakers/web/make.sh OUT          the bank of sounds a game plays: about six minutes on four cores

## Using it

- **Sound:** `squeak(tread_under(COURT_HIGH), swept_court(), seed)`, then `run` for each thousandth of a second of a slide, or `skid` for a foot that lands and stops itself (`$SQUEAK`).
  `in_hall` adds the echo of a sports hall (`$HALL`).
- **Shoe:** `puts_on(athlete, sneaker(COURT_HIGH), floor)` after the pose is set and before `enter` (`$SHOES` and `lib/on_feet.cap`, after keel-athletes' `$PHOTO`). The people's own code is unchanged.
- A person and the shoes together are close to the compiler's limit of 250,000 nodes: `$WORN` in `sources.sh` is a list that fits. A whole match and the shoes do not fit in one program yet.
- **In a game's page:** `web/shoes.js` with `shoes.mp3`, `shoes.json` and `hall.mp3` from `web/make.sh`. Give it each person's hips and ankles once a picture and it makes the footfalls, squeaks and pivots
  itself, basketball and netball shoes each with their own; the top of the file says how. The squeak takes about 100 times as long to work out as to hear, which is why the bank is made beforehand.

## How the squeak comes about

Each ridge of the tread is a sheet of rubber cut into small squares that stretch, shear and lose some of what bends them. The floor pushes on what touches it, never pulls, and rubs less the faster
the rubber goes. Nothing says when a ridge sticks, slips or lifts, or what the pitch is. Bands of quicker slip run along the ridge, one after another at regular times, and the air
that the rubber moves is the squeak. Djellouli and others filmed the like under a basketball shoe ([Nature 650, 891, 2026](https://doi.org/10.1038/s41586-026-10132-3)). In their films the rubber opens all
along its length; **ours slips all along but lifts only near one end**, so the likeness is not complete.

| Published | Here |
|---|---|
| Pitch goes with one over the height of the rubber ([Physics Today](https://physicstoday.aip.org/quick-study/a-peek-into-the-physics-of-squeaky-sneakers)) | Over 28 slides (3 to 9 mm, 2 to 3.5 m/s) 22 gave a clear note, and in those the pitch went as height to the power -1.08 |
| Pitch hardly depends on speed | In the same 22, speed to the power -0.09. It is not smooth: at some heights the pitch jumps by up to a third between speeds |
| A real basketball shoe: about 4,800 pulses a second, the same as its pitch ([Science News](https://www.sciencenews.org/article/basketball-sneakers-squeak-physics)) | Court high: 4,670 in a steady slide at 2.5 m/s, 4,200 to 4,800 in most slides, with a second note near 2,200. Its first tread, 4.5 mm high, gave 2,000. The new one, 3.5 mm, lies in the published range of thickness (4.1 on average, 3.5 on one shoe: [RunRepeat](https://runrepeat.com/guides/best-outdoor-basketball-shoes)) but **was picked for its steady notes**, so this is no longer a prediction |
| Court shoes on polyurethane grip by 0.95 when sliding; about 0.8 is enough for athletes ([study](https://ojs.ub.uni-konstanz.de/cpa/article/view/1672/1574)) | 0.77. The grip's fall with speed was put in, so this is a check of range only |
| Ridges give a clear note, flat rubber a broad noise | Ridges give a clear note. **Flat soles were not compared** |

### Beside real courts

**David listened on 26 December 2026 and says the squeaks "have a long way to go".** So the table below measures too little. No game should use these sounds yet.

Four clips on public sound effect pages were played in a browser and measured there: two of a single shoe, two of players in a hall, some 45 squeaks. The game's sounds were measured the same way.

| | Real clips | Ours |
|---|---|---|
| Strongest note, a second | 2,000 to 5,600; most near 2,100, 2,700, 3,300, 4,000 and 5,500 | 2,100 to 4,700, and pairs of shoes differ by a further -15 to +20 in 100 |
| A second note | often half or twice the first, 5 to 15 dB softer; some jump from one to the other | the same: 4,600 with 2,200, 5 to 10 dB softer, and jumps between them |
| How much of the sound is in the strongest note | 0.4 to 0.75 | 0.4 to 0.78 |
| How long | 30 to 270 ms | 30 to 310 ms, with the hall |
| How many | about 2.5 a second in the busier hall | 3 to 5 a second among the 16 people of the netball match |
| Loudness beside footfalls | squeaks stand well above them | **far too soft**: raised by a set amount, the same for all, in `web/pack.py` |

Landing at 3 m/s with 15 kg behind the foot on a swept floor, each shoe stops itself in 51 to 54 thousandths of a second, over 97 to 101 mm:

| | Strongest note, a second | dB at 1 m | | Strongest note, a second | dB at 1 m |
|---|---|---|---|---|---|
| Court high | 4,360, then 2,720 | 55 | Suede cupsole | 5,350 | 66 |
| Court low | 4,500 | 56 | Baseline | 2,450 | 63 |
| Daily runner | 4,490 | 51 | Chunky | 1,940 | 68 |
| Canvas plimsoll | 1,400 | 70 | Slip on | 2,090, with others as strong | 65 |
| Canvas high | 1,390 | 70 | Gum trainer | 2,020 | 61 |

On a dusty floor Court high slides 143 mm and is silent (-14 dB).

## Supposed, not measured

- Every shoe's tread, hardness and foam (`lib/treads.cap`), and that rubber is 2.5 times as stiff at these pitches as when pulled slowly (hardness to stiffness is Gent, 1958).
- How the grip falls with speed (1.3 to 0.5), the dusty floor, the 0.05 mm of sliding it takes the grip to change, and the 0.01 mm gap the air creeps through.
- The push of a landing, 1,500 newtons in 30 thousandths of a second, and what the hall's walls give back.
- We found no published loudness of a squeak.
- What a landing foot has to stop in the game's sounds, 45 kg (the leg and half the body); when a shoe lets go (`web/shoes.js`); the floor's weight and bounce (`lib/steps.cap`).

## Not there yet

- The floor's own ringing, and ridges that bend sideways.
- The people's skeleton has no toe joint: the shoe bends, the toes inside do not.
- On a person the shoe's cloths and leathers show as plain colours; the weaves are in `lib/shelf.cap`, for shoes by themselves.
- Pictures were judged by eye, not against photographs of shoes. The uppers still look soft, more like clay than like leather pulled over a last; edges of panels are too thin; the padding round the ankle
  does not show.
- Creases, scuffed foam and worn treads are drawn the same on every pair.
- Netball and basketball have been handed `web/shoes.js`; see their own notes for whether they play it yet.
