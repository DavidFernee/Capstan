# Keel sneakers

Ten types of sneaker, all our own designs, on the feet of Keel's shared people, and the squeak each one makes on a court. The squeak is worked out from the rubber, the tread, the foam and the
floor. No recording is used, either as the sound or to shape it.

    research/keel-sneakers/check.sh                 after `make native`: 54 checks, under a minute
    build/portrait WHICH TURN BEND WIDE SAMPLES     a picture of one shoe
    build/worn WHICH POSE WIDE SAMPLES              a picture of one on a person's feet
    build/squeaks WHICH SPEED FLOOR HALL            one landing slide, as pascals, 48,000 a second

## Using it

- **Sound:** `squeak(tread_under(COURT_HIGH), swept_court(), seed)`, then `run` for each thousandth of a second of a slide, or `skid` for a foot that lands and stops itself (`$SQUEAK`).
  `in_hall` adds the echo of a sports hall (`$HALL`).
- **Shoe:** `puts_on(athlete, sneaker(COURT_HIGH), floor)` after the pose is set and before `enter` (`$SHOES` and `lib/on_feet.cap`, after keel-athletes' `$PHOTO`). The people's own code is unchanged.
- A person and the shoes together are close to the compiler's limit of 250,000 nodes: `$WORN` in `sources.sh` is a list that fits. A whole match and the shoes do not fit in one program yet.
- The squeak takes about 100 times as long to work out as to hear, so a game must have its squeaks worked out beforehand.

## How the squeak comes about

Each ridge of the tread is a sheet of rubber cut into small squares that stretch, shear and lose some of what bends them. The floor pushes on what touches it, never pulls, and rubs less the faster
the rubber goes. Nothing says when a ridge sticks, slips or lifts, or what the pitch is. Places where the rubber has let go run along the ridge, one after another at regular times, and the air they
move is the squeak. That is what Djellouli and others filmed under a basketball shoe ([Nature 650, 891, 2026](https://doi.org/10.1038/s41586-026-10132-3)).

| Published | Here |
|---|---|
| Pitch goes with one over the height of the rubber ([Physics Today](https://physicstoday.aip.org/quick-study/a-peek-into-the-physics-of-squeaky-sneakers)) | Over 28 slides (3 to 9 mm, 2 to 3.5 m/s) 22 gave a clear note, and in those the pitch went as height to the power -1.08 |
| Pitch hardly depends on speed | In the same 22, speed to the power -0.09. It is not smooth: at some heights the pitch jumps by up to a third between speeds |
| A real basketball shoe: about 4,800 pulses a second, the same as its pitch ([Science News](https://www.sciencenews.org/article/basketball-sneakers-squeak-physics)) | **Court high is too low:** 2,000 a second with an overtone at 4,100. Its rubber's height and stiffness are supposed, not measured from that shoe. We have not tuned it |
| Court shoes on polyurethane grip by 0.95 when sliding; about 0.8 is enough for athletes ([study](https://ojs.ub.uni-konstanz.de/cpa/article/view/1672/1574)) | 0.77. The grip's fall with speed was put in, so this is a check of range only |
| Ridges give a clear note, flat rubber a broad noise | Ridges give a clear note. **Flat soles were not compared** |

Landing at 3 m/s with 15 kg behind the foot on a swept floor, each shoe stops itself in 51 to 54 thousandths of a second, over 97 to 101 mm:

| | Strongest note, a second | dB at 1 m | | Strongest note, a second | dB at 1 m |
|---|---|---|---|---|---|
| Court high | 2,000 | 62 | Suede cupsole | 5,350 | 66 |
| Court low | 3,000 | 60 | Baseline | 2,450 | 63 |
| Daily runner | 4,490 | 51 | Chunky | 1,940 | 68 |
| Canvas plimsoll | 1,400 | 70 | Slip on | 2,090, with others as strong | 65 |
| Canvas high | 1,390 | 70 | Gum trainer | 2,020 | 61 |

On a dusty floor Court high slides 143 mm and is silent (-5 dB).

## Supposed, not measured

- Every shoe's tread, hardness and foam (`lib/treads.cap`), and that rubber is 2.5 times as stiff at these pitches as when pulled slowly (hardness to stiffness is Gent, 1958).
- How the grip falls with speed (1.3 to 0.5), the dusty floor, the 0.05 mm of sliding it takes the grip to change, and the 0.01 mm gap the air creeps through.
- The push of a landing, 1,500 newtons in 30 thousandths of a second, and what the hall's walls give back.
- We found no published loudness of a squeak, so the loudness is not checked.

## Not there yet

- The floor's own ringing, the slap of the foot, and ridges that bend sideways.
- The people's skeleton has no toe joint: the shoe bends, the toes inside do not.
- On a person the shoe's cloths and leathers show as plain colours; the weaves are in `lib/shelf.cap`, for shoes by themselves.
- Pictures were judged by eye, not against photographs of shoes.
- Netball and basketball do not call this yet.
