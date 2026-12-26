# Cars: driving and crashing

Civil road vehicles only. No people, and no injuries: speeds, dents and forces.

| | Where | Check |
|---|---|---|
| Cars that crumple, live | `lib/clash.cap` | `check_clash.sh` |
| Twelve staged crashes of real cars | `programs/staged.cap`, `staged_trials.cap` | the same |
| Seventy side impacts, two from behind | `programs/sided.cap`, `side_trials.cap` | the same |
| Tyres | `road_tyre` in `lib/vehicle.cap` | `keel-twin/programs/skid_checks.cap` |
| The 18 road vehicles | `keel-twin/road/driving.cap`, and `crashing.cap` for crashes | `drive_checks`, `skid_checks`, `road_crash_checks` in `keel-twin/check.sh` |

## Using it

```
World w=world(480);  w.passes=2;  w.slope(0,si(8,10));
Clash c=clash(w);
int a=c.add(hull,front,back,half_width,low,high,modern_car(1400));     // a Rigid of your own, bow towards -x; lengths si(), from its centre
int b=c.block(x,z,half_x,half_z,low,high);                             // a wall or a post that does not give
w.load();
v.act();  c.act();  w.step();                                          // each step, in this order
```

| What | Call |
|---|---|
| push between them in this step, N, 1/2^28 | `c.force` |
| energy in its dents so far, J, 1/2^28 | `c.cars[a].took` |
| its outline now, in its own axes, m, 1/2^26, every 0.1 m | `c.cars[a].px[i]`, `pz[i]` |
| how far each of those places is pushed in | `c.cars[a].dent(i)`; the most, `worst()` |
| wheels that the metal has reached | `c.lames(v,a)` |
| push for a dent of d, for each metre of width | `k.front_a+q_mul(k.front_b,d)`, `k` a `Stiffness` |

A road vehicle of keel-twin: `crushable(c,m)` once, `wrecked(c,m,a)` after, and `seen_with(m,vehicle_of(i,0),c.cars[a])` to draw her as the crash left her. `keel-twin/programs/crash_photo.cap` does all three.

## Against real crashes

RICSAC, twelve staged crashes, Calspan, 1978 (public domain; printed whole in EDC's reference library, EDC-1006, appendix II). Stiffness is the published mean for each size of car (CRASH3). Nothing was tuned to these crashes.

| | 480 steps a second | 240 |
|---|---|---|
| jolt each car takes (speed change), out by, mean of 23 | 14% | 13% |
| worst | 41% | 43% |
| where they come to rest, half within | 40% of the way they went | not measured |
| three in four within | 78% | |

For comparison, the best known program for this (SMAC, in SAE 900102) missed the paths by about 25% before tuning and 9% after.

A Toyota Yaris into a wall at 56.3 km/h: 383 mm dented on the mean stiffness of cars of its weight, 451 mm measured.

**Into a post.** A post drags in the metal to either side of it, sloping 2 to 1, so a front folds round it. Against Nystrom and Kost's line through 19 real cars driven into rigid posts (SAE 920605), a 1,270 kg car, middle on:

| km/h | ours, mm | the line |
|---|---|---|
| 30 | 418 | 400 |
| 40 | 538 | 583 |
| 50 | 651 | 765 |
| 60 | 756 | 947 |

The slope was picked from four (0.7, 1, 2, none) as nearest to that line, so this is a fit and not a test. It was picked before fronts went in further than the dent they keep (below), which has taken a little off each.

**In the side.** 70 tests by the United States' agency, cars of 1994 to 2006, a 1,356 kg barrier at 54 or 62 km/h, as Johnson tables them (thesis, Virginia Tech, 2011, appendix B). Every other test was set aside before anything was run. The rest gave one figure: how fast a side stiffens, 7.0 (WinSMASH, the agency's program, has 8.1 on the mean of its cars). On the 35 set aside:

| | ours, mean | real, mean | each test out by, mean |
|---|---|---|---|
| metal pushed in, seen from above | 0.520 m2 | 0.525 m2 | 17%; 30 of 35 within a quarter |
| deepest place | 316 mm | 338 mm | 12% |
| jolt across | 27.4 km/h | 24.6 km/h | 12% |
| the barrier's own dent | 0.193 m2 | 0.147 m2 | 62% |

**From behind.** Stiffness is the mean of WinSMASH's five sizes of car. The same barrier at 79 km/h over seven tenths of the back: a Hyundai Accent of 2009 is shortened 641 mm, the real one 666. A Honda Civic of 2022: 653 mm, the real one 400.

**Known misses**

- Newer backs, such as that Civic's, are stiffer than ours. One car is too few to set a figure by.

- Tests 4 and 12 end far from where they should: up to twice the way they went. In test 4 both cars veer late, and how they were steered is not known.
- The backs and sides of small cars are dented too little: 17 inches against 36 in test 4.
- One corner in test 6 is dented 45 inches where the real one has 2.
- Both come of the stiffnesses more than of the working. In the side and rear tests the real striking front is hardly marked (2 to 6 inches) while the other car goes in 19 to 36. By the published figures a full-size front would be in 31 inches by the time a small car's side is in 19. Softer sides and backs would cure it, but fitting them to these twelve crashes would leave nothing to test against, so for cars of the 1970s they stand. Modern cars have the softer ones above.
- Metal drags in its neighbours only against walls and posts. Between two cars it was tried and taken out: jolts and resting places came out no better, head-on dents worse.
- Turning in empty space drifts by 3 parts in 1,000 at 480 steps a second, and under 1 in 1,000 at 1,920. It comes from the wheels' joints.

## Tyres and brakes

Anti-lock brakes shorten a stop from 97 km/h, lightly and fully laden. Measured: NHTSA, SAE 1999-01-1287.

| Ground | Ours | Measured |
|---|---|---|
| dry concrete | 7%, 6% | 10%, 13% |
| wet asphalt | 7%, 6% | 11%, 17% |
| wet sealer (fitted) | 22%, 22% | 18%, 27% |
| loose gravel (fitted) | 23%, 23% longer | 30%, 25% longer |

Two kinds of ground were fitted to those same figures, so they are no test. Stops from 100 km/h are 19% longer than testers timed for the electric SUV and 11% for the wagon; with tyres that kept all their grip they were 13% and 6%.

Driven round and round at 80 km/h the cars hold 0.71 to 0.87 g and lean 4.0 to 6.5 degrees for each g. No figure measured on these models has been found to set beside that.

## Guesses

Each is marked ASSUMED or SUPPOSED where it stands in the code.

- Metal on metal rubs at 0.55. Springing back at once: 3 cm at first, and less the deeper the dent. A front then comes out to its lasting dent at a metre a second.
- Vans, utes and tall wagons have a car's back, though WinSMASH has them stiffer.
- Past 0.6 of the way out from the middle a front is less and less braced, and past 0.75 not at all, as it is past the rails.
- In the side tests: the cars' lengths and widths, by weight, and a barrier that rolls freely.
- Vans and utes crush as cars of their weight. Trucks and buses are twice as stiff as the heaviest of those: nothing published was found.
- How high the parts that meet are; when a wheel jams; that a dent of 0.3 m stops the engine.
- The shape of the tyres' load figures is one car tyre's (Pacejka), quoted from memory, and used for trucks too.
- How stability control brakes. Sliding tyres lose most of what they lose by 10 m/s.

## What a crash leaves

`keel-twin/road/crashing` draws the metal, `breaking` what comes off the front, `glazing` the glass and `leaking` the pools, which are `lib/spilt.cap`. `keel-twin/programs/wreck_checks.cap` checks them.

Two tests by the US National Highway Traffic Safety Administration set what to look for: a [2019 Honda Insight into a wall at 56 km/h](https://nrd-static.nhtsa.dot.gov/reports/vehdb/v10000/v10300/v10387R001.pdf) and a [2024 Nissan Leaf into a pole](https://www.youtube.com/watch?v=9KFKhh1Imp0). Nothing was copied from either.

| What | Seen in the tests | Ours |
|---|---|---|
| Bonnet | folds up along one crease in large flat sheets, off the wings, hinge holding | the same; the height of the crease comes from both halves keeping their length |
| Windscreen | the Honda's had a few cracks, the Leaf's was covered in them; both held | cracks once its frame is 5 mm out of shape; 10 mm at the wall, 40 to 120 mm at posts |
| Side windows, struck from ahead | whole | whole |
| Side window, pole into her side at 33 km/h | a 1990 Taurus's broke about 10 thousandths of a second after the touch | 12 |
| How small toughened glass breaks | 69 to 240 pieces in 5 by 5 cm (US DOT laboratory) | 99 |
| Bumper skin and lamps | the Honda's skin stayed on; the Leaf's tore off, lamps gone | the same; but ours breaks both lamps at the wall and the Honda broke one |
| Bonnet and windscreen, wall at 48 km/h | US rule FMVSS 219: no more than 6 mm into the 76 mm before the glass | never in it, ten kinds of car |
| 40 ml of water, engine oil, brake fluid on level concrete | wet 117, 585 and 840 cm2 ([PNNL-14577](https://pnnldoc.pnnl.gov/main/publications/external/technical_reports/PNNL-14577.pdf)) | 156, 692 and 908 |

The last row is less of a test than it looks: how deep each lies at rest was taken from the same table. How much there is to leak is from the [Toyota Corolla hybrid's handbook](https://manual.toyota.jp/corolla/2605/hev/ja_JP/contents/vhch08se010401.php).

SUPPOSED, and marked so in the code: how far a frame or a lamp may bend before it breaks, when the bumper's clips let go, how fast bits fly, how far in the radiator, sump and bottles split, the size of the holes, and the hollows in the road.

The pillar's damage is not here. It is `research/keel-buildings/lib/pillar.cap`, of the building crashes (#1405).

## What keeps people safe

`lib/seated.cap` sits a crash test dummy in a front seat: `lib/dummy.cap`'s, with Hybrid III's published weights, seen from the side. `keel-twin/road/guarding` lets the airbags off, brakes by itself and draws them. It is a safety study: a dummy, never a person, and in no game. `keel-twin/programs/guard_checks.cap` checks it.

| What | Published | Ours |
|---|---|---|
| Head, belted, wall at 56 km/h | 49.6 g after 66 ms, HIC 202 ([2019 Honda Insight](https://nrd-static.nhtsa.dot.gov/reports/vehdb/v10000/v10300/v10387R001.pdf)) | 57.4 g after 45 ms, HIC 276 |
| Chest, for 3 ms together | 46 g, its most after 71 ms (the same) | 50.8 g after 70 ms |
| The same, belted without a bag; with neither | not found | HIC 2,629; 15,318, its head stopped dead by the wheel |
| When a front bag goes off | at the like of a wall at 8 to 14 mph and up (NHTSA) | not at 8 mph, at 14 mph and over |
| Side bags in that wall test | did not go off | do not |
| Pole into her side at 32 km/h | curtain full about 30 ms after the touch ([Volvo, 1998](https://developer.volvocars.com/assets/eva/1990-1999/TheInflatableCurtainICANewHeadProtectionSysteminSideImpactsOhlundAPalmertzCKornerJNygrenMBohmanK1998.pdf)) | let off after 10, full after 35 |
| Struck from behind at 16 km/h, the [insurers' seat test](https://www.iihs.org/media/d71952c9-4e3a-4e43-ab6e-eae25f59972a/oRbIIA/Ratings/Protocols/current/head_restraint_protocol_dynamic.pdf) | | neck bends back 8 degrees; 47 without a headrest |
| Brakes by herself for something standing, dry road, 10 to 80 km/h | must not touch it ([49 CFR 571.127](https://www.law.cornell.edu/cfr/text/49/571.127)) | stops 1.6 to 23 m short |
| The same at 60 km/h, wet; icy | no rule | stops 4 m short; hits at 51 km/h |

One car's dummy is one test, not proof. The speed at which bags go off was set between the two published ones, so that row is no test of it. The head's peak comes 20 ms too early. How much gas the bag holds is SUPPOSED, and matters: with 78 litres in place of 90 the head all but reaches the wheel. The dummy moves only fore and aft, so it is not used for blows from the side, and how hard its chest is pressed in is not worked out. Real radars often miss walls and posts; ours does not.

**Putting right how suddenly a front stops.** The dummy showed that our cars stopped in 40 ms, too soon. The crush law's figures are for the dent left afterwards, but a front goes in further than that and comes back out: 1.39 times as far at 56 km/h, by [a fit to US wall tests of cars from 2004 on](https://engrxiv.org/preprint/download/7697/12575/10872) (Vaughan, a preprint; the tests scatter widely). Fronts now do. The energy is the same and so is the dent; the sedan stops in about 53 ms, and the twelve staged crashes come out as before. The rebound is still sharper than a real one: our car is free of the wall some 60 ms after the touch, the Honda was after 93.

**Steam** rises from the coolant as a plume does over a small hot place (Morton, Taylor and Turner, 1956). How much of the coolant's heat goes into it, and how soon it fades, are SUPPOSED.

## Not here


The metal does not tear. Nothing rides up over anything. Trucks with trailers cannot be crushed. Bits do not knock against each other. The engine is drawn moving back but does not stiffen the front when it meets the bulkhead. How far the metal is in is the crash's; the folds, cracks and bits are drawn from that and change nothing in it.
