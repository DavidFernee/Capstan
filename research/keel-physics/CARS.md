# Cars: driving and crashing

Civil road vehicles only. No people, and no injuries: speeds, dents and forces.

| | Where | Check |
|---|---|---|
| Cars that crumple, live | `lib/clash.cap` | `check_clash.sh` |
| Twelve staged crashes of real cars | `programs/staged.cap`, `staged_trials.cap` | the same |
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
| jolt each car takes (speed change), out by, mean of 23 | 13% | 15% |
| worst | 43% | 46% |
| where they come to rest, half within | 41% of the way they went | not measured |
| three in four within | 78% | |

For comparison, the best known program for this (SMAC, in SAE 900102) missed the paths by about 25% before tuning and 9% after.

A Toyota Yaris into a wall at 56.3 km/h: 394 mm dented on the mean stiffness of cars of its weight, 451 mm measured.

**Known misses**

- Tests 4 and 12 end far from where they should: up to twice the way they went. In test 4 both cars veer late, and how they were steered is not known.
- The backs and sides of small cars are dented too little: 17 inches against 36 in test 4.
- One corner in test 6 is dented 45 inches where the real one has 2.
- Both come of the stiffnesses more than of the working. In the side and rear tests the real striking front is hardly marked (2 to 6 inches) while the other car goes in 19 to 36. By the published figures a full-size front would be in 31 inches by the time a small car's side is in 19. Softer sides and backs would cure it, but fitting them to these twelve crashes would leave nothing to test against, so they stand.
- Tried and taken out: metal that drags its neighbours in with it, so that no dent slopes more steeply than 1 in 2, 1 in 1 or 2 in 1. Jolts and resting places came out no better, head-on dents worse.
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

- Metal on metal rubs at 0.55. Springing back: 3 cm at first, and less the deeper the dent.
- Sides and backs of modern cars, in the proportion to the front that a 1970s compact has.
- Vans and utes crush as cars of their weight. Trucks and buses are twice as stiff as the heaviest of those: nothing published was found.
- How high the parts that meet are; when a wheel jams; that a dent of 0.3 m stops the engine.
- The shape of the tyres' load figures is one car tyre's (Pacejka), quoted from memory, and used for trucks too.
- How stability control brakes. Sliding tyres lose most of what they lose by 10 m/s.

## Not here

Nothing folds, tears or comes off. Nothing rides up over anything. Trucks with trailers cannot be crushed. Glass, engines and people are not in it. In the pictures, how far the metal is in is the crash's; its waves and how the roof follows are for the look of it. Windows do not break.
