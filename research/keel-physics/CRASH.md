# Crashes, against real ones

**Status:** experimental. For simulation and games. **Not for engineering, safety or certification**, and not evidence that any real vehicle is safe.

`research/keel-physics/check_crash.sh` runs everything here in under half a minute, after `make native`.

| File | What it has |
|---|---|
| `lib/crumple.cap` | `Crush`: a part that crushes and stays crushed, as a curve of force against depth. Curves from A and B, from one crash test, or from the strength of a metal. `Smash`: a row of masses, such as a train |
| `lib/collide.cap` | `RailRam`, a train on its rails, against a `Crumpler`, a vehicle that is a body of the World with a `Crush` for each patch of its sides |
| `lib/hewn.cap` | a ship's planks from any timber in [`research/keel-materials`](../keel-materials/README.md) |
| `programs/crash_trials.cap`, `programs/hewn_checks.cap` | what follows |

## What the engine had before this

Rigid bodies, friction, bounce, stacking and rolling, checked against formulas to parts in a million. Vehicles, joints and water are in later branches. Only a wooden ship's planks could be damaged. **No metal could bend, crumple or tear, and nothing had been compared with a real accident.**

## Aims

Written before the program first ran, though after rough sums by hand for the first locomotive tests, the Yaris, the railway cars and the tubes, to see whether the method was worth building. They have not been changed since.

| Quantity, in tests that the curves were not fitted to | Aim |
|---|---|
| Lasting dent or crush | within 25% |
| Time until two bodies go together | within 25% |
| Greatest force | within 25% |
| Energy taken in | within 10% |
| Crush of coupled railway cars, from a curve made from one such car | within 15% |

## Results

16 meet the aim and 6 miss it. One of the 14 is the test its curve was made from, so it is not a prediction.

**A 130 ton locomotive into the side of a standing 1973 sedan** ([FRA-OR&D-76-03](https://rosap.ntl.bts.gov/view/dot/11113), 1975). The car's side is the average for full-size cars in the CRASH3 program, A 176.5 lb/in and B 47.1 lb/in2, as printed in [a 1993 paper](https://journal.nafe.org/ojs/index.php/nafe/article/download/519/489), whose table gives no units: they are taken from its program output.

| | Engine | Measured | Out by |
|---|---|---|---|
| Test 1, 51.9 mph: dent at the middle of the door posts | 34.6 in | 37.3 in | -7% |
| until the car goes with the locomotive | 85 ms | 84 ms | 1% |
| Test 3, 49.1 mph: dent | 35.3 in | 29.8 in | 18% |
| until the car goes with it | 91 ms | 110 ms | -18% |

- **Changed after the first run.** At first the locomotive had a flat front. The dents were out by -2% and 25%, the times by -20% and -35%, and the last missed its aim. The report's table of events has the coupler touch 21 ms before the front, so the coupler was put in, 0.46 m ahead.
- **Not quite the same things.** The measured dent is how much nearer the door posts came to each other; the engine's is the deepest dent the flat front made. For test 3 the report gives the end of the hard acceleration, not the moment of equal speed.
- The two real tests were alike and their dents differ by a quarter, so nothing could match both closely.

**The same into the left front wing: missed, badly.** The real cars were thrown 93 and 90 ft along the track and 32 and 35 ft to the side. The engine sends them 204 to 549 ft along and 2 to 31 ft to the side, depending on how far along the car it is struck, which I did not find in the report. The locomotive here never brakes, the car stays a box, and nothing tears off or digs in. Do not trust where a car lands. These are printed and not counted above.

**Railway passenger cars** (FRA: [one car](https://rosap.ntl.bts.gov/view/dot/8444/dot_8444_DS1.pdf), [two cars](https://railroads.dot.gov/sites/fra.dot.gov/files/fra_net/14721/FRA%20Two%20Car%20Impact%20Nov%202000.pdf), [train to train](https://rosap.ntl.bts.gov/view/dot/9890/dot_9890_DS1.pdf)). The curve is made from the first test's peak, average and crush; its shape between them is assumed.

| | Engine | Measured | Out by |
|---|---|---|---|
| Two cars into a wall, 26.25 mph: crush of the first | 5.4 ft | 5.5 to 6 ft | -2% |
| greatest push between them | 662,000 lb | 872,000 lb | -24% |
| energy taken in | 4.6 MJ | 4.65 MJ | -1% |
| Train into a standing train, 30 mph: crush of the leading car | 16.5 ft | 21.75 ft | -24% |

In the last the real car rode up over the locomotive, which this cannot do.

**A small car into a wall at 35 mph** (Toyota Yaris, NHTSA tests [5677](https://nrd-static.nhtsa.dot.gov/reports/vehdb/v00000/v05600/v05677R001.pdf) and [6221](https://nrd-static.nhtsa.dot.gov/reports/vehdb/v00000/v06200/v06221R001.pdf)). With class averages of the 1980s the dents are **40% and 28% too deep: missed**. Newer cars are stiffer. With a curve made from the first test, the second is out by -12%. So a modern vehicle needs one crash test of its own, which `tested_crush` turns into a curve.

**Square steel tubes under a falling weight**, the crush worked out from the metal's strength alone ([Abramowicz and Jones 1984](https://www.academia.edu/34549065/Dynamic_axial_crushing_of_square_tubes), ten of their tests, read from a scan). **Four of ten miss.** Nine of the ten crush too far; the average is 23% too far and the worst 69%. (Until 25 December 2026 this said that six missed, by 31% on average. Every tube had been given a length of 240 mm; they are 100 to 289 mm long, and now have their own.) The first peak of force is left out, and the strength of steel at speed is the lower of the two published ways of reckoning it. Neither was adjusted to fit.

**The arithmetic.** Train into train, energy adds up to 1 part in a million and momentum is kept. Struck off the middle, energy never rises; an earlier version gained 9 kJ in 28,500 when a patch slid off the coupler, which this check found. The same crash twice is the same to the last bit, and a step allocates nothing. The dent at 240 steps a second is 4% deeper than at 7,680.

## Ships

`timber_of(stuff,state)` builds a ship's planks from the materials library. Jarrah from the library gives the same accident to the last bit as the figures in `timber.cap`. The *Enterprize* on the rock of `timber_checks.cap` at 1 m/s, planked all in one timber, wet:

| | Bays broken | Greatest blow | Deepest dent |
|---|---|---|---|
| Grey ironbark | 3 | 811 kN | 5.1 mm |
| Jarrah | 4 | 511 kN | 5.5 mm |
| White oak | 4 | 429 kN | 5.6 mm |
| Oregon | 4 | 422 kN | 10.6 mm |
| Baltic pine | 4 | 351 kN | 8.7 mm |
| Huon pine | 4 | 338 kN | 6.9 mm |

No real grounding was found to compare these with. Nails still take the wood's weight from its name in `siding.cap`, not from the library.

## Fast and accurate

| | Fast: built | Accurate: not built |
|---|---|---|
| How | a curve for each part | a mesh of the structure, metal that bends, folds and tears |
| Cost | about 40 millionths of a second a step on one core of this cloud machine: at 240 steps a second, about 1% of the core | [a published Yaris model](https://www.ccsa.gmu.edu/wp-content/uploads/2016/10/2010-toyota-yaris-detailed-validation-v2.pdf) of 1.5 million nodes took 5 h 58 min on 16 processors for 0.2 s |
| Needs | one crash test, or a class average | the shape and thickness of every panel |
| Gives | dents, speeds and forces to about a quarter | folds, tearing, pieces coming off |

**Recommended: both.** The fast one for anything live. The accurate one worked out beforehand, for a film or to make curves for the fast one, starting with one tube against the tests above before any vehicle. It would be far coarser than that Yaris; its cost is not known until the tube is done.

## Assumed

The sedan's length, width and height (5.64, 2.02 and 1.2 m) and that its weight is spread evenly; the locomotive's front, 3.05 m wide and 0.1 to 1.83 m above the rail; the coupler's width and height; friction of 0.7 on the ground and 0.4 on the front; how stiffly crushed metal springs back; the Yaris's no-damage speed of 5 mph.
