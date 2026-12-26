# Crashes, against real ones

**Status:** experimental. For simulation and games. **Not for engineering, safety or certification**, and not evidence that any real vehicle is safe.

`research/keel-physics/check_crash.sh` runs everything here in under half a minute, after `make native`.

| File | What it has |
|---|---|
| `lib/crumple.cap` | `Crush`: a part that crushes and stays crushed, as a curve of force against depth. Curves from A and B, from one crash test, or from the strength of a metal. `Smash`: a row of masses, such as a train |
| `lib/collide.cap` | `RailRam`, a train on its rails, against a `Crumpler`, a vehicle that is a body of the World with a `Crush` for each patch of its sides |
| `lib/folds.cap`, `programs/fold_trials.cap` | sheet metal that folds, plate by plate, and its checks (`check_folds.sh`) |
| `lib/pileup.cap`, `programs/pileup_trials.cap`, `programs/pileup_checks.cap` | whole trains, live: carriages that couple, crush, climb, fold and leave the rails; a car at a crossing; buffers ([below](#whole-trains-live)). `check_pileup.sh`, half a minute |
| `lib/dummy.cap`, `programs/dummy_trials.cap` | a crash test dummy struck by a tram's front, for safety research only ([below](#a-crash-test-dummy-and-a-tram)). In `check_pileup.sh` |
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

16 meet the aim and 6 miss it. One of the 16 is the test its curve was made from, so it is not a prediction.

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

| | Fast | Accurate |
|---|---|---|
| How | a curve for each part | a mesh of thin plates that bend, stretch and fold (`lib/folds.cap`) |
| Cost | about 40 millionths of a second a step on one core of this cloud machine: at 240 steps a second, about 1% of the core | a quarter of a tube 37 or 49 mm wide: from about 15 minutes to over an hour on one core |
| Needs | one crash test, or a class average | the shape and thickness of every panel, and how its metal yields |
| Gives | dents, speeds and forces to about a quarter | the folds themselves, one by one |
| So far | trains, cars, tubes | one kind of tube. No tearing, no welds, no vehicle |

The fast one is for anything live. The accurate one is worked out beforehand, for a film or to make curves for the fast one.

### Square steel tubes, folding

The same published tests as above, with the crush worked out from the metal and the mesh alone. Nothing was fitted to the tests.

| Test | Accurate | Measured | Out by | Aim, 25% |
|---|---|---|---|---|
| 1 | 109.5 mm | 107.4 mm | 2% | meets |
| 2 | 165.6 mm | 161.0 mm | 3% | meets |
| 3 | 25.2 mm | 19.8 mm | 27% | **misses** |
| 4 | 27.8 mm | 31.2 mm | -11% | meets |
| 5 | 79.4 mm | 80.7 mm | -2% | meets |

- **Only these five of the ten were tried.** The model is a quarter of a tube and its mirror images, so it can only fold alike on opposite sides. The other tubes did not fold that way, and what it would give for them says nothing.
- 8 to 10 parts in 100 of the energy goes into a weak spring that holds the plates in shape, not into the metal. Real metal has no such spring.
- The plates are 1/16 of a side across. Finer ones have not been run to the end, so how much of each figure is owed to the size of the plates is not known.
- The tube is pressed in and out by a twentieth of its thickness near its top, or it would not know where to fold. That figure is chosen, not measured.
- Folds that touch slide without friction. Nothing tears.

## Whole trains, live

`lib/pileup.cap` runs whole trains into each other fast enough for a game. Each carriage is a stiff box on two bogies with an end that crushes at each end. The push goes down the train from coupler to coupler, throws ends out of line, and lifts one floor over another. A bogie pushed sideways harder than its weight can hold climbs the rail and comes off. The same library has a car at a crossing and the buffers at the end of a line.

Only the end curves of the US cars were made from a test, the one-car test above. **None of the aims above was written for these; the figures are shown, not scored.**

**A US train at 30 mph into a standing one** ([FRA, 31 January 2002](https://rosap.ntl.bts.gov/view/dot/9890/dot_9890_DS1.pdf)).

| | Engine | Measured |
|---|---|---|
| Crush of the leading car | 5.0 m | 6.6 m |
| Crush of the cars behind it | none | none |
| Taken in by crushing, couplers and ends rubbing | 12.2 MJ | about 13 MJ |
| The carriages behind | leave the rails and zigzag, all three | zigzag at the first three joints |
| The standing locomotive and wagons | come off too, two of them | stayed in line, **missed** |
| How far it all went | 14 to 15 m | about 43 m, **missed** |
| Until all was still | 4.8 s | 9.6 s, **missed** |

- **The crush rests on a guess.** The leading car climbed onto the locomotive. It does so here because the locomotive's floor is supposed to be 10 cm higher, which was put in after a first run with level floors gave 4.2 m. The report's floor heights were not found.
- It stops too soon because too many bogies come off and plough. Off the rails they rub at half their weight, the same as [the Volpe Center's model of derailments](https://railroads.dot.gov/sites/fra.dot.gov/files/fra_net/1515/ASME_RTDF2007_46009.pdf) assumes. How hard the brakes were on is not known.
- Until 26 December 2026 this went 85 m. Ends that slid aside were then crushed for the whole way they came closer, and carriages were too firm on their bogies to buckle.

**Two US cars at 26 mph into a wall** ([FRA, 4 April 2000](https://railroads.dot.gov/sites/fra.dot.gov/files/fra_net/14580/ord0122a.pdf)).

| | Engine | Measured |
|---|---|---|
| Crush of the first car | 1.4 m | 1.8 m |
| The cars out of line where they join | none | 0.38 m, **missed** |

**A Comeng suburban train at 47 km/h into a standing goods train, Craigieburn, Melbourne** ([4 May 2010](https://vic.gov.au/sites/default/files/2023-10/2010-05-14-Train-to-Train-Collision-Craigieburn-Copy.pdf)).

| | Engine | Measured |
|---|---|---|
| How far the suburban train went on | 12 to 15 m | about 16 m |
| How far the goods train was pushed | 32 to 37 m | about 30 m |
| Greatest, on the suburban train | 3.6 g | 6 g at most |
| Leading bogie | stays on | came off, **missed** |

- How its ends crush, and that the goods locomotive's brakes were on, are supposed.

**A locomotive into a standing sedan**, the US tests of 1974 above, with this library's simpler car.

| | Engine | Measured |
|---|---|---|
| Test 1, dent | 28.5 in | 37.3 in |
| Test 3, dent | 28.6 in | 29.8 in |
| Until the car goes with the locomotive | 49 and 53 ms | 84 and 110 ms, **missed**: there is no coupler ahead of the flat front |
| Into the front wing: along, and to the side | 82 to 263 ft, 34 to 75 ft | 93 and 90 ft, 32 and 35 ft |

- The last depends on where along the car it was struck, which was not found. Five places were tried, 1.4 to 3.0 m from its middle. The nearest is 2.6 to 3.0 m. The car also spins three or four times, which is more than is likely: nothing here digs in, snags or rolls over.

**The simulator's own trains, X'Trapolis 100 of six carriages.** No figures for how their ends crush are published, so those are supposed, at about what EN 15227 asks of newer trains. At 5 km/h they couple and nothing bends. At 80 km/h into a standing one, the ends between carriages lose about half a metre to a metre each. On a bend of 300 m the carriages fold and come off. On straight track, into a standing train, nothing leaves the rails at 60 km/h. At 80, 97, 120 and 130 km/h bogies come off in both trains, and carriages lie up to 3 m out of line. The end of the struck train crushes by 3.2 m at 80 km/h and by 4.6 m at 97 and above, and from 120 the striking one crushes as far. At 120 the train stops in about 8 seconds and 80 m, and the front ends feel 12 g. We expected more folding than that at 120 on straight track, and have no real crash like it to compare. Do not take these for how the real train would do.

**What it leaves out:** carriages do not bend in the middle or tear open, throw nothing off, and do not come to lie across a third. Only next neighbours are kept out of each other, to 55 cm at the corners in the worst crash tried, which is within the crushed end. A train on the other track is not touched by one that falls over.

**Cost:** with twelve carriages, about 2 ms for each sixtieth of a second as WebAssembly on this cloud machine (Node 22). No phone was tried. It allocates nothing once the trains are added.

## A crash test dummy and a tram

A safety study, not part of any game. `lib/dummy.cap` stands a Hybrid III dummy, the kind used in real tests, in front of a tram and gives what its gauges would read. No injury is reckoned or drawn.

**The tests:** in Prague, trams ran into such a dummy at 5, 10, 15 and 20 km/h, once facing the tram and once side on ([Sensors 2023, 23, 8819](https://doi.org/10.3390/s23218819), read through PubMed, for the head; [MM Science Journal, June 2023](https://www.mmscience.eu/journal/issues/june-2023/articles/analysis-of-pedestrian-tram-collision-phenomena-possibilities-of-simulation-models-validation/download), for the hip). Ours first, measured in brackets:

| | 5 km/h | 10 km/h | 15 km/h | 20 km/h |
|---|---|---|---|---|
| **14T, front leans back.** Facing it, head, g | 27.5 (18.8) | 44.2 (42.6), set by this | 54.3 (64.9) | 57.9 (114.1) |
| Facing it, HIC15 | 29 (11) | 90 (49) | 172 (108) | 265 (261) |
| Side on, head, g | 8.3 (3.5) | 7.6 (5.6) | 14.9 (10.5) | 31.7 (26.8) |
| Side on, hip, g | 6.6 (5) | 13.6 (17) | 19.5 (29) | 25.5 (42) |
| **T3, upright.** Facing it, head, g | 24.8 (37.2) | 49.2 (49.3), set by this | 73.7 (53.5) | 98.5 (123.4) |
| Facing it, HIC15 | 17 (15) | 93 (56) | 256 (134) | 528 (296) |
| Side on, head, g | 4.5 (3.5) | 8.3 (8.4) | 16.6 (15.5) | 78.9 (29.5) |
| Side on, hip, g | 6.1 (7) | 15.2 (17) | 22.8 (32) | 34.0 (54) |

**A rough model.** With the HIC for the side blows, which the program prints, 12 of 38 figures are within a quarter and 33 within a factor of two. The worst is the T3 side on at 20 km/h, where HIC15 comes out ten times too high. Do not use it to judge a real vehicle.

- **Fitted:** one stiffness for each tram, where the head strikes, to its head figure at 10 km/h facing.
- **From the dummy's own papers:** the [weights and heights](https://www.humaneticsgroup.com/sites/default/files/2020-11/um-h-h3-50m_ped_rev_a.pdf); and its head, chest and knee from the tests every such dummy must pass ([49 CFR 572, subpart E](https://www.govinfo.gov/content/pkg/CFR-2020-title49-vol7/pdf/CFR-2020-title49-vol7-part572.pdf)).
- **Supposed:** the shape of both fronts (foremost 0.35 m up, leaning back 15 degrees or upright, windscreen from 1.1 m), how stiff they are lower down, the hip's and the side's softness, and how stiff neck, waist and legs are. The T3's real front leans forward below its bumper.
- It is flat, in one upright plane. Nothing shows how it falls, or whether it goes under.

**What makes the blow softer**, head g and HIC15, facing the train. The tests stop at 20 km/h, so **nothing to the right of that column is checked.**

| Front | 10 km/h | 20 km/h | 30 km/h | 40 km/h | 50 km/h |
|---|---|---|---|---|---|
| Upright, metal at head height | 49 / 93 | 99 / 528 | 149 / 1,486 | 199 / 3,108 | 250 / 5,562 |
| Leaning back, metal at head height | 75 / 227 | 105 / 626 | 150 / 1,558 | 191 / 2,848 | 256 / 5,024 |
| Leaning back, windscreen at head height | 44 / 90 | 58 / 265 | 80 / 633 | 107 / 1,157 | 133 / 2,089 |
| The same, half as stiff | 32 / 53 | 45 / 154 | 58 / 344 | 83 / 678 | 103 / 1,107 |

In this model what matters is how soft the front is where the head lands, and speed. Leaning the front back does little by itself. The French guide takes a HIC15 of 1,000 as the limit for a tram at 20 km/h ([guide to tram fronts](https://balise.documentation.developpement-durable.gouv.fr/docs/Balise/0065/Balise-0065813/EN_GT_TW_Guide_Bout_avant_V2_Signe.pdf.pdf)).

## Assumed

The sedan's length, width and height (5.64, 2.02 and 1.2 m) and that its weight is spread evenly; the locomotive's front, 3.05 m wide and 0.1 to 1.83 m above the rail; the coupler's width and height; friction of 0.7 on the ground and 0.4 on the front; how stiffly crushed metal springs back; the Yaris's no-damage speed of 5 mph.
