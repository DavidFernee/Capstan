# Keel materials

How materials behave: what is known of each, where each number came from, and what is not known. Capstan only: no C, no JavaScript, no outside library. Whole numbers throughout, so the same input gives the same answer to the last bit. How surfaces *look* is separate, in [`research/keel-k7/lib/materials`](../keel-k7/lib/materials/materials.cap); a material here only names its look.

```
research/keel-materials/check.sh        # after `make native`
```

## Stage 1: the record (`lib/record.cap`)

```java
if (let e = jarrah.known(WET, STIFFNESS)) { ... } else { ... }     // MPa; the compiler makes you say what to do if it is missing
jarrah.figure(WET, STIFFNESS).source()                              // who says so, or "ASSUMED: why"
jarrah.sheet()                                                      // every figure, unit, range and source, then what is missing
```

- **Twenty-four properties**, each with one fixed unit: density; stiffness; strength in tension, compression, shear and bending; hardness; toughness; stretch at breaking; thermal expansion, conductivity and specific heat; damping, which says how long it rings; for timber, how much it shrinks; and, for ground, friction angle and cohesion.
- **A missing figure is `none`, never nought.** A figure is sealed: a program cannot read it without meeting the case where it is missing.
- **Along and across the grain, dry and wet, loose and packed** are kept apart. Timber never answers for one with the other. Metal, stone, glass and rubber are taken as the same wet as dry, which is not true of porous stone and brick.
- **Every figure says where it came from.** One with no source, below nought, over 1,000,000 or outside its own range is refused: it reads as missing and says why.

`known()` allocates a little, so it is for setting up and not for a physics step.

## Stage 2: the materials (`lib/stuffs.cap`, `lib/timbers.cap`, `lib/makings.cap`, `lib/origins.cap`)

A hundred and nineteen: forty-three timbers; twenty metals; stone, brick, mortar, concrete, glass and ice; plastics, fibreglass, cork and rubbers; leather, wool, cotton and flax canvas, seven ropes and six plant fibres; and six kinds of ground. [`FIGURES.md`](FIGURES.md) lists every figure, its source and what is missing: **1222 published, 316 ASSUMED, 1043 missing**.

**What counts as published.** Only a figure whose page was opened for this work, or whose table was seen in a search engine's extract, which its source then says. Many of the metals' are of the second sort, from makers' and property sites. Figures believed to be in a standard or handbook that nobody opened are ASSUMED, name the book, and say "to be checked".

- **Well sourced:** the timbers' density, bending, stiffness, crushing and hardness, green and dry (but Huon pine green); the four rocks, measured by the US Bureau of Mines, with one standard deviation either side; glass; lead, and most of mild steel, bronze, copper and aluminium; concrete; friction angle and density of most ground; manila and hemp rope.
- **Guesses put to the test.** Shear and strength across the grain were guessed from density for most timbers. 54 of those guesses have now been replaced by the Wood Handbook's measured figures, and were out by 13% on average in shear, 18% in crushing and 13% in pulling across the grain, 41% at the worst, and not much more often high than low. That is what to expect of the ones that are left.
- **Pulled along the grain,** clear timber was guessed to bear what it bears bent. The Wood Handbook has 24 species pulled apart green, and the guess was 43% too low for them on average. The library now takes 1.80 times the bending strength, and a range from the least to the most. Leaving each species out in turn, the rule misses it by 18% on average and 47% at the worst; Baltic pine, measured by others, by 9%. This is for clear straight pieces: for a real board use `real_pulled`, below.
- **Mostly assumed:** canvas, by its thickness; and brick bent, pulled and cracked. Flax canvas is measured by width, on a thickness that is assumed. For any cloth whose weight is known, use `lib/canvas.cap`.
- **Brick** is a soft one of 13 MPa. Its stiffness is now measured on solid brick of its strength, 3 to 6 GPa: it had been that of a stronger brick, 11.9, more than twice too stiff. Its bending strength (1.1 MPa) and toughness (0.39 MPa root m) are ASSUMED still: 1.29 times its strength in tension, a measured average, and the energy that cracks brick (`crack_tough` in `lib/force.cap`), measured on stronger brick and taken down in proportion. `old_brick_stuff()` has measured stiffness, 0.9 to 4.1 GPa, and conductivity.
- **Leather** had been taken three times too stiff: 300 MPa, against 94 to 100 measured on vegetable-tanned cow hide. Other hides, tanned otherwise, will differ.
- **Slate** pulled apart and crushed are from a property site's table of typical stone, not from the slates whose bending and stiffness are here; that table's own slate is about a quarter as stiff. Taken the same wet as dry, like the other stones, though slate bent wet loses a third.
- **Mortar and brickwork** have strength only, at six months, from one study. Their density, stiffness and toughness are missing.
- **One quarry is not another.** The basalt is Dresser basalt at 440 MPa, about as strong as rock gets. Melbourne's bluestone is a separate material here, lighter and weaker. The limestone is Salem, an Indiana building stone.
- **For the buildings session.** `roofing_steel_stuff()` with `load.cap`'s `corrugated_shape` is corrugated iron as sold now; for old sheets use wrought iron or mild steel in the same shape. `cement_lime_brickwork_stuff()` was tested whole at Delft. Its density, 1,586 to 1,618 kg/m3, now stands in for walls in lime and in hydraulic lime, ASSUMED. `old_brick_stuff()` is the range for hand-made brick anywhere. Bluestone has its density and bending strength from Lara; its strength in compression is ASSUMED.
- **Not here:** any test of a Hawthorn brick (only of new ones made to look like it), or clay tile. Low strength concrete may stand in for early concrete, but it is a modern figure.
- **Huon pine** has published figures dry, from The Wood Database, which does not say where it had them. Its green ones are those times what seven softwoods keep when green, ASSUMED: 45 MPa in bending. `timber.cap` has 62 for the ship's planks above the water, which is what the library gives at 17 to 18% moisture; in air at 75% humidity it gives 69.
- **The thirty-one timbers in `timbers.cap`** have published bending, stiffness, crushing and nearly all their hardnesses, green and dry, from one set of sheets. The sheet prints dark red meranti softer dry than green; its dry hardness is left out.
- **Shear, and strength across the grain, come from density** for most timbers: the Wood Handbook's fits to the species it tested, ASSUMED. Against published figures for white oak, jarrah and Baltic pine they are out by between -33% and +29%.
- **The new metals and plastics** come mostly from two teaching tables of averages. Specific heats come from tables seen in search extracts, for the kind of thing and not this alloy; four are still unchecked. Timber's is the Wood Handbook's own formula. Plastics soften with warmth and time, which is left out.
- **Strength across the grain** for green jarrah is a fifth of its strength along it, ASSUMED in `timber.cap`; white oak's ratio, 0.19 green, supports that. Dry jarrah goes by its weight (stage 4zp).

**For the physics session.** `jarrah_stuff()` in the WET state and `huon_pine_as_in_timber_cap()` give the figures in `research/keel-physics/lib/timber.cap` to the last bit. There are eight, not seven. `check.sh` compares them with the file itself.

## Stage 3: pairs (`lib/pairs.cap`)

```java
Pair p = pair_of(copper_stuff(), mild_steel_stuff());      // either way round
p.figure(DRY, GRIP_STILL)                                  // published, or missing
p.or_estimate(WET, GRIP_STILL)                             // published if there is one, or else a guess marked ASSUMED
```

Grip still and moving, bounce, rolling resistance, and wear, each dry, wet and greased, and on loose and packed ground.

- **4,408 of the 132,714 figures a full table would hold are published,** nearly all of them grips, and most from one rule in the Wood Handbook for any smooth timber on anything smooth and hard. They come mostly from compilations, not from the experiments behind them. Rolling resistance is published for railway wheels and for car tyres on concrete, sand, gravel and soil; wear for mild steel on itself.
- **Bounce is still a guess here for all but three pairs.** Glass balls on granite, brass and rubber are published; they showed the guesses for stone on stone and for rubber to be wrong, and both are changed. For metals `load.cap`'s `bounces_back` works it out from the speed.
- **Wear's K** is a third of what many books print, because they put a 3 under the line of Archard's formula and this library does not.
- **Where it is bad:** the Wood Handbook gives 0.3 to 0.5 for smooth dry timber moving on something smooth and hard. An experiment on timber on steel ([Villar-García 2022](https://doi.org/10.3390/f13071078), chestnut; not read in full) measured 0.17. The library keeps the Handbook's; 0.4 is 135% over that experiment.

## Stage 4: under load (`lib/load.cap`)

Plain functions of force, shape and strength that know nothing of ships. Each states its units; none allocates, but those that make a shape or a `Bite`, for setting up. A call takes about an eighth of a microsecond on one core here, on average. The logarithm, its inverse, sine, cosine and tangent were rewritten, which made the whole set 5.5 times faster (100,000 rounds took 3.04 seconds and now take 0.55) and the logarithms more exact. The planked ship's results did not change.

| | |
|---|---|
| Bend, stretch, buckle | `bend_stress`, `bend_give`, `bend_breaks`; `pull_stress`, `pull_give`, `pull_breaks`; `coil_stiffness`; `euler_load`, `column_breaks` |
| Touch, dent | `touch_radius`, `touch_sinks`, `touch_pressure` (Hertz); `dent_ductile`, `dent_timber`, `pressed_in` |
| Bounce | `first_dents`, `bounces_back` |
| Score, wear | `drag_ductile`, `drag_fibrous`, `drag_brittle`; `worn_ml`, `worn_deep` (Archard) |
| Crack, shatter, tear | `crack_runs`, `crack_safe`, `crack_starts`; `pane_stress`; `sheet_tears` |
| Crumble | `ground_holds`, `slope_safety`, `cut_stands`, `ground_bears`, `ground_sinks` |

- **A hard point sinks no deeper than it stands out.** After that the smooth face round it bears the rest, and `Bite.left_over` says how much. How far it stands out belongs to the object.
- **Each kind fails its own way:** metal heaps up along a groove, fibres tear, and brittle things flake once the point is pressed past the load that starts a crack.
- **Range:** products are worked as logarithms, so a 0.2 mm wire and a ship's beam use the same function. An answer over 30,000 million comes back as `FULL`. Nothing here stops the program.

**Against textbooks:** beams, a rod, a pipe, a coil spring, Euler, Rankine, Archard, a pane, a crack, a footing and a cut in clay agree with separate floating-point arithmetic within 60 parts in a million, and Hertz's approach within 1,002, which is rounding at 3.5 thousandths of a millimetre. `timber.cap`'s own functions agree within 40. A heap of sand poured on a table settles at its angle of friction within 130 parts in a million; that shows the rule is applied rightly, not that real sand does so.

**Dents in timber, against measurement.** `timber.cap`'s rule, kept here as `pressed_in`, lets wood crush at one pressure however deep the dent. Against Janka's test in white oak it is 75 to 80% low in force, so dents from small hard things come out several times too deep. `dent_timber` replaces it: wood bears more the deeper a ball goes, by Meyer's law with the index 5/2 of [Koczan 2021](https://doi.org/10.1186/s10086-020-01938-4), fixed by the timber's Janka hardness.

It was then tried on a test it was not made from, Brinell's: a 10 mm ball under 100 kgf. Janka's number is published as 1.37 ± 0.13 or 1.48 ± 0.27 times Brinell's.

| Janka's number over Brinell's | `dent_timber` | The old rule |
|---|---|---|
| White oak | 1.48 | 8.1 |
| Oregon | 1.40 | 5.0 |
| Baltic pine | 1.39 | 4.8 |
| Jarrah | 1.56 | 9.7 |
| Spotted gum | 1.62 | 6.9 |

For Baltic pine it gives a Brinell number of 21 MPa; 19 is published, with a range of 13 to 24. A rock of 0.45 m radius on green jarrah with 20 kN dents it 0.56 mm by this rule and 0.98 by the old. The Enterprize in `research/keel-physics` uses this rule now. Nothing that broad has been compared with a measurement, and the spring-back after the load has gone is left out.

**Bounce, against measurement, where it is bad.** `bounces_back` makes the bounce of a metal ball fall as the fourth root of speed. Steel balls measured at 0.7 at 5 m/s gave 0.1 at 200 m/s; the rule makes that 0.28. It is for a few metres a second at most. With a yield stress from a slow test it is also on the dead side.

**Still crude:** the shares of a groove that heap up or tear are ASSUMED. For cracks in brittle things, the form of the formulas was checked in [Lawn 1984](https://pmc.ncbi.nlm.nih.gov/articles/PMC6692287), but their three constants are from memory: the papers that give them could not be opened. Damp, which that paper says can lower the load that starts a crack a hundredfold, is left out. They are for a point pressed, not dragged. No creep, fatigue, rate of loading, temperature, rot or rust. Beams carry one load, at the worst place.

## Stage 4b: change, and more of force (`lib/change.cap`, `lib/force.cap`)

| | |
|---|---|
| Damp, warmth and time on timber | `damp_timber`, `warm_timber`, `held_share` |
| Fire | `hot_steel_yield`, `hot_steel_stiffness`, `chars_deep`, `burns_deep` |
| Weather | `first_rust`, `rusts_away` |
| Timber struck over and over, and quickly | `timber_blows`, `blows_leave`, `quick_strength` |
| Tiring under repeated load | `steel_tires`, `aluminium_tires`, `timber_tires`: `bears`, `lasts`; `swing_worth`, `life_used`, `shape_rests` |
| Heat | `grows_by`, `held_stress`, `heat_through`, `warms_by`, `chill_cracks`, `chill_share` |
| Slant, twist, notch, yielding | `slant_strength`; `twist_stress`, `twist_breaks`, `twist_turns`; `joint_stress`; `notch_stress`; `bent_load`, `bent_stays` |
| Struck | `struck_force`, `struck_gives`, `struck_lasts`, `struck_from_above` |
| Rope | `rope_holds`, `tail_needed`, `knot_leaves`; `rope_pulls`, `rope_work`, `rope_catches` |
| Real timber | `size_leaves`, `knot_in_timber`, `slope_leaves`, `real_timber`, `real_stiffness` |
| Each piece its own | `one_piece` |
| Ringing and floating | `sound_runs`, `rings_at`, `taut_rings`; `floats_under` |

- **Checked against** separate floating-point arithmetic, within 60 parts in a million for all but the hot steel (1,000, against printed examples) and the time of a blow (200). Bending past yield is checked by adding up strips, a blow by stepping a mass on a spring. That shows the sums are right, not that the world obeys them.
- **Read in a source:** timber's damp, warmth, time under load and tiring; the first year's rust; knots, from one laboratory's tests of 8 mm rope.
- **From memory, so ASSUMED:** how rust slows after a year, and the numbers in `chill_share`.
- **Tiring is for smooth polished bars in dry air.** `shape_rests` says what a notch, a shoulder or rough turning costs, from tests of 1921. Rust, welds and salt water are left out.
- **The strengths in `FIGURES.md` are for small clear pieces of timber.** A real plank has knots, sloping grain and size: `real_timber` takes what those cost. The knot rule was read from a garbled copy and wants checking.
- **`one_piece` gives each plank its own strength,** the same every run, spread as clear timber of one species is. The *Enterprize* in `research/keel-physics` is planked with it.
- **A blow is the most it can be:** nothing is lost and the struck thing weighs nothing.
- **Hot steel and char** describe the material in a fire, not whether a building is safe in one.
- **`chill_cracks` is for a chill without limit.** Used alone it would crack a pane at 53 degrees that in truth bore 270 in a blast of air. Divide it by `chill_share`.
- `check.sh` calls every one of these with every argument from nought to a million: none stops the program.

## Stage 4c: seams and fastenings (`lib/seams.cap`, `lib/fasten.cap`)

| | |
|---|---|
| Damp in the air, boards that move | `air_damp`, `board_moves`, `seam_open`, `seam_presses`; `damp_heat` |
| How long | `settles`, `settles_in`, `seam_shuts_in`; `SOAKING`, `IN_AIR` |
| Drawn out | `nail_draws`, `drift_draws`, `screw_draws`, `coach_screw_draws`; `WORKED_LOOSE`, `CLENCHED` |
| Clenched right through | `nail_parts`, `head_pulls` |
| Pushed sideways | `pin_bears`, `bolt_bears`, `nail_bears`; `bolt_along`, `bolt_across`, `nail_side` |

- **A jarrah plank 150 mm wide,** long in air at 65% humidity and 15 degrees, holds 12% of water. Soaked, it wants to be 12 mm wider if sawn flat, 8 on the quarter. In a hot dry spell, 40% at 28 degrees, it shrinks 2 mm on the quarter. That is why a planked ship is kept wet.
- **Shrinkage is published for 34 timbers,** round the rings and across them. Not for Baltic pine, hoop pine, red gum or ironbark.
- **`air_damp` gives the Wood Handbook's own table** to a tenth of a per cent. Its nail, screw and bolt rules are fits to many tests, pulled soon after driving: a smooth nail in timber that has been wet and dried can keep only a quarter.
- **`pin_bears` was written from memory,** because the copy of it was garbled. It agrees with the European code's form of the same rule in all six ways that a pin can fail.
- **How long it takes** goes by Fick's law, with one measured speed for a eucalypt under water and one for oak in air. A 3 mm seam between 150 by 45 mm jarrah planks, sawn flat and wetted on one side, shuts in 1.2 days. The planks are nine tenths swollen in 20 days, and take 110 to dry as far in air. The speed really rises with moisture and warmth and differs from timber to timber, so count on a factor of two or three and no better.
- **Left out:** cupping, caulking, how wet timber creeps and lets go, and rust in the hole.

## Real timber, pulled (`real_pulled` in `lib/force.cap`)

A tie, a rafter's foot or a chair's rail is pulled, and knots and sloping grain cost it more than they cost a beam.

- **Knots** go by 450 spruce boards pulled apart at Zurich: those that take up a quarter of the section leave 57% of the strength, and half of it 33%. A knot at the edge is worse, by as much as the American grading rule has it for beams.
- **Sloping grain** goes by the Wood Handbook's formula, at the safer end of its range: one in five leaves 39%.
- **A whole board without a knot** bears 0.7 of what a small clear piece does: ASSUMED, from spruce alone.
- **Tested against others:** 796 spruce timbers pulled and 696 bent, also in Switzerland. Over knots from a tenth to a half of the section, `real_pulled` is 6 to 20% under what those tests say, which is the safe side.
- **Carried to other timbers** without a test: nothing was found for hardwoods with knots. It gives an average, not a figure to build by: half of all boards are weaker.

## Stage 4d: a ruined well (`lib/wells.cap`)

Say how far down a dug well's lining is broken, and it works out the rest.

| | |
|---|---|
| Does the ground stand? | `bank_stands`, `ground_slumps`, `lining_squeezed` |
| What fills the shaft | `rubble_fills`, `stuff_fills`, `shaft_holds` |
| How much water still comes | `well_gives`, `plug_passes`, `well_choked` |
| How long it takes to clear | `clears_in` |

- **What broke it is not worked out,** whether flood, age or war. Explosives, blast and traps are outside this library.
- **Tried on an old well of Beersheba,** 3.8 m across and 13.5 m to the water, as Robinson measured it in 1838; its lining and the depth of water are ASSUMED. With 4 m of lining fallen in, the shaft holds 3.6 m of rubble. Through loose stones nearly all the water still comes; through the same depth of loess, a two-thousandth of it. Four men digging and six hauling, in three shifts, clear it in about a day.
- **Against the record:** wells at Asluj, filled with earth and great masses of concrete, were clear some five days after work began in October 1917 (Gullett, chapter XXII). Their depth is not given, so this is no test of the rule; and lumps of concrete that must be broken up are left out.
- **ASSUMED:** what a man digs and hauls in a day, how much more room stone takes when it has fallen, and that all the water comes up from below. Water draining out of the ground behind a broken lining, foul water and falls on the people clearing it are left out.

### Against real tests

None of these was used to make a rule. `more_checks.cap` prints them.

| Test | How far out |
|---|---|
| Six hollow cast iron pillars with rounded ends, Hodgkinson, 1840: `column_breaks`, PINNED | -11% to +8% |
| Four of the same with flat ends, taken as ENDS_FIXED | +11% to +18%, too strong: no real end is held quite fast |
| Twenty timbers in a furnace, [Njankouo 2005](https://orbi.uliege.be/handle/2268/29652): `burns_deep`, by density | 15% on average, 40% at worst |
| The same, `chars_deep`, Eurocode 5's two rates | 13% on average |
| Hot glass in a blast of air, stress when it cracked, [Malou 2013](https://www.irsm.cas.cz/materialy/cs_content/2013/Malou_CS_2013_0000.pdf) | -8%, against the authors' own reckoning |
| Smooth nails drawn from a Brazilian hardwood, [forty of each](https://hrcak.srce.hr/file/499161): `nail_draws` | +43% and +72% by its density in air; +14% and +37% by the specific gravity in the paper's text, which does not agree with it |
| Bearing under a bolt, along the grain, in a Malaysian hardwood, [137 tests](https://jresm.org/wp-content/uploads/resm2023.864me0821.pdf): `bolt_along` | +30%; it was tested at 19% moisture and the rule is for 12% |
| 6061 aluminium at 10 million swings | +5% |
| Twelve steel bars turned until they broke, [Moore and Kommers 1921](https://www.ideals.illinois.edu/items/5148), given only the swing each steel rests at | 7% on average, 25% at worst |
| Weights dropped to break sisal and nylon rope, [Newman and Wheeler 1945](https://nvlpubs.nist.gov/nistpubs/jres/35/jresv35n5p417_A1b.pdf): `rope_catches` | -16% to -31%: real rope takes more when it is sudden |
| Two footings on sand, 630 to 710 kPa, Muhs and Weiss 1973: `ground_bears` | 551 to 807, by which sand and depth is taken |
| Glass balls on brass at 1.74 m/s, 0.77 to 0.80: `bounces_back` | 0.24 for soft brass, 0.72 for hard: poor for soft metal |
| Janka's and Brinell's tests of timber | above, under stage 4 |
| Steel balls at 200 m/s: `bounces_back` | +178%: do not use it at such speeds |

The pillars' figures were read from a scan, and the stiffness of their iron is this library's, not Hodgkinson's. Nothing here has been compared with a test of a whole ship, wall or roof.

## Stage 4e: canvas and sails (`lib/canvas.cap`)

```
int bears=cloth_bears(q_int(590),Q_ONE/2,LINEN_THREAD);            // kN for each metre of width: 590 g/m2, half its thread each way
int push=wind_presses(qn(1225,1000),speed,SQUARE_SAIL);            // Pa
int pull=canvas_pulls(push,belly_curve(deep,belly));               // kN/m; set it against bears
bears=q_mul(bears,q_mul(weather_leaves(months),slit_leaves(slit,SLIT_OWN)));
```

Cloth is reckoned by weight and width, as sailmakers and mills do, not by thickness. There is also `corner_pulls` for the pull near a corner ring, `seam_bears` for sewing, and `splits_in`, which goes backwards from a strength to the wind that splits the sail.

**A sail like one of the *Enterprize*'s.** She [carries](https://en.wikipedia.org/wiki/Enterprize_(replica)) 190 m2 in ten sails of hand-sewn flax. This is one square sail of about a tenth of that. The steady wind that would split it, in knots:

| Weather it has had | In the middle | At a corner ring, one layer | Four layers | Middle, with a 300 mm slit |
|---|---|---|---|---|
| None | 257 | 41 | 82 | 103 |
| 4 months | 230 | 37 | 74 | 92 |
| 9 months | 165 | 26 | 53 | 66 |
| 12 months | 158 | 25 | 51 | 63 |

So by this reckoning steady wind does not split a sound sail in its middle: it fails first at its corners, which is why they are patched. Sails that blow out are flogging, chafed, badly aged or already torn.

**Flogging.** A slack sail flaps like a flag, and each time it comes taut its edge has to stop its own weight at once. `flap_speed` gives the speed of the edge, `snap_pull` the most that one snap can pull, and `flogs_in` the least wind in which one snap could split it. For the same sail, in knots:

| Weather it has had | Flapping as flags mostly do | As widely as any flag measured | With a 100 mm slit | With a 300 mm slit |
|---|---|---|---|---|
| None | 201 | 103 | 54 | 32 |
| 4 months | 162 | 83 | 44 | 26 |
| 9 months | 83 | 43 | 22 | 13 |
| 12 months | 76 | 39 | 20 | 12 |

In 18 knots one snap pulls up to 4.9 kN/m, against 0.27 for the same wind filling the sail: eighteen times as much. The slit columns are for the usual flapping. These are **the worst that one snap could do**, not what a sail usually suffers: all the edge's speed is taken to come along the cloth and to stop at once, and none of the give in the weave is allowed for. No measurement of a flogging sail was found to test it. The speed comes from [48 paper flags in a wind tunnel](https://arxiv.org/pdf/2602.06237), all heavier for their size than a sail. What thousands of snaps do is not here.

- **Tested on four pulls.** [Two linen canvases](https://pmc.ncbi.nlm.nih.gov/articles/PMC12429563/), pulled to breaking along warp and weft, were found after `cloth_bears` was written, and it was not changed for them: it is out by 10% on average and 18% at the worst. They are artists' canvas, less than half as heavy as sailcloth. Their threads were shared out by count.
- **And on a sail.** From figures seen in extracts, HMS *Victory*'s fore topsail bears [18.4 kN/m](https://www.researchgate.net/publication/242414208) now, at [some 30%](https://www.spectroscopyeurope.com/article/raman-spectroscopy-forensic-conservation-unique-marine-artefact-hms-victory-trafalgar-sail) of new strength, so about 61 when new. `cloth_bears` gives 55 for modern linen, 11% less. The two cloths' weights may differ, so that is agreement and no more.
- **Measured:** the loss in weather, on untreated cotton duck in New Orleans; flax is taken to be the same. Months count only while the sail is out in it, day and night.
- **ASSUMED:** the sail's size, 5 m by 4, its belly of 0.5 m, its cloth, the 50 mm at the corner ring, the four layers, and 1.2 for the wind's push. Ask her sailmaker.
- **Slits** are set by one test of an airship's cloth, which is glued to a film. Loose canvas should do better.
- **Stiffness** is the average of those same four pulls, which run from 2.4 to 5.7 for each unit of weight. Warp is the slacker.
- **Left out:** wear from flogging, chafe, wet, rot, ropes sewn to the edges, reef points, and any slant between the pull and the threads. The corner formula is for a stiff sheet, not cloth.

## Stage 4f: rope rigging (`lib/rigging.cap`)

`rope_bears` gives what a rope bears by its size round, `rope_stretches` and `rope_stiffens` how far it gives under a pull and how stiff it is there, `soaked_pull` what rain does to a tight one, `TAR_LEAVES` and `sea_leaves` what tar and sea water cost. A `Stayed` is a mast with its shrouds: `leans(push)` says how far its hounds move, `weather_pull` and `lee_pull` what each side then bears.

**A mast like one of the *Enterprize*'s,** redwood, with hemp shrouds. The wind is square to the ship and steady:

| Shrouds set up to | Wind, knots | Lean at the hounds, m | Weather shroud, share of its strength | Lee shroud |
|---|---|---|---|---|
| 5% of their strength | 18 | 0.10 | 8% | 2% |
| | 40 | 0.67 | 23% | slack |
| 10% | 18 | 0.10 | 13% | 7% |
| | 40 | 0.54 | 24% | slack |
| 20% | 18 | 0.10 | 23% | 17% |
| | 40 | 0.48 | 33% | 7% |

So long as the lee shrouds stay taut, how hard they are set up makes no difference to how far she gives. What setting up does is keep them taut in more wind: once they go slack she leans half as easily again.

- **ASSUMED:** everything about her but the redwood and the hemp. Hounds 12 m up, shrouds 2.7 m out, three a side, 4 1/2 inches round, new; the mast 300 mm through and held at the deck; half of her 190 m2 of sail on it, half its push at the hounds. No heel, no pull from ahead or astern, no topmast. She would not carry that sail in 40 knots.
- **Stretch.** Hemp is now measured: [six pulls](https://pure.manchester.ac.uk/ws/portalfiles/portal/199779180/Abdulla_et_al_Eng_Struct_Oct21.pdf) of 6 mm rope stretched 6.3 to 6.9% at breaking, and pulled evenly all the way. This stage first took 9 to 18%, from manila and sisal, and had the mast lean two to three times too far; every table from here on has been worked again. That rope was plaited and thin: thick laid rope, when new, should give more at first. New manila gave 5.5% under 0.3 of its breaking pull and 9% at breaking. Worked rope stretches less, and rope under a steady pull creeps: neither is here.
- **Tar** takes a fifth of hemp's strength, by a US Army manual; a quarter, by two older books at second hand.
- **Rain.** A tight untarred rope that would shrink 3% goes from a tenth of its strength to nearly a half, and one that would shrink 6% breaks itself. The manuals do say to slacken off ropes in the wet. How much hemp shrinks when it is held was not found, so give your own figure.
- **The sea:** Atkins and Purser's trial of 1936 under Plymouth Pier. White hemp was gone in a year; steeped in Stockholm tar it kept 57%. That is for rope left in dirty water, not for rope aloft.
- **Not tested** against any real mast or rope but the figures above.

## Stage 4g: which gives first (`lib/aloft.cap`)

An `Aloft` joins the three before it: one steady wind on a square sail loads its cloth, its corners, the sheets that hold them, the yard, the shrouds and the mast. `used(part, wind)` is the share of its strength each is using, `breaks_in(part)` the wind that breaks it, `goes_first()` the weakest. `gust_lifts` says how much more a sudden gust does than a steady wind.

**One like the *Enterprize*'s,** redwood mast, Oregon yard, hemp and flax. The steady wind that breaks each part, in knots, with every sail left up:

| | Cloth | Corner | Sheet | Yard | Shroud | Mast | First |
|---|---|---|---|---|---|---|---|
| As new | 257 | 82 | 115 | 69 | 86 | 53 | mast |
| No patches at the corners | 257 | 41 | 115 | 69 | 86 | 53 | corner |
| Sail a year in the weather | 158 | 51 | 115 | 69 | 86 | 53 | corner |
| Shrouds set up to 5%, not 10% | 257 | 82 | 115 | 69 | 86 | 51 | mast |
| Shrouds set up to 20% | 257 | 82 | 115 | 69 | 84 | 56 | mast |
| Mast rotted hollow to 260 of its 300 mm | 257 | 82 | 115 | 69 | 78 | 43 | mast |
| Rotted to 280 mm | 257 | 82 | 115 | 69 | 75 | 37 | mast |
| A gust that comes on in one second | 257 | 82 | 115 | 69 | 77 | 47 | mast |

- **The mast goes first because hemp stretches:** it bends as its shrouds take up, and once the lee ones are slack it carries more of the push itself. Setting them up harder helps a little, and squeezes it more. With a weathered sail the corner goes just before it.
- **Rot hides.** A mast rotted to a shell 20 mm thick at the wall still stands, and still bears 43 knots. At 10 mm it is using 44% of its strength just to stand in its rigging in a flat calm. Investigators found masts [rotten inside](https://www.pressherald.com/2025/07/31/rockland-schooners-mast-had-rotted-before-fatal-snap-coast-guard-finds/) after two fatal breaks, the schooner *Grace Bailey* in 2023 and the [*Amicitia*](https://onderzoeksraad.nl/en/onderzoek/breakage-of-mast-harlingen/) in 2016. That is the same way round, and not a test: their sizes were not looked up.
- **ASSUMED:** every size but her half beam, 2.7 m, and half her sail, 95 m2. The timber keeps 0.7 of its strength for knots and grain; half the push comes at the hounds; 400 kg swings there. **Change any of these and the order can change.** Ask her crew for the sizes.
- **Upright.** The ship is taken not to lean, which is wrong in any wind that matters: the next stage lets her, and the answer changes. She would also have shortened sail long before.
- **Left out:** flogging, waves, the topmast, stays fore and aft, the bowsprit and the fittings. The *Pride of Baltimore II* lost [both masts in 2005](https://www.yachtingmonthly.com/news/gone-by-the-board-25451) because her bowsprit broke, which this could not show.
- **Not for deciding whether a real mast is safe.**

## Stage 4h: leaning (`lib/heel.cap`)

An `Afloat` is a ship by her weight, stiffness, sail and the angle at which the sea gets in at her hatches. `heels_to(wind)` is how far she leans, `floods_in()` the wind that puts her hatches under, and `heeled_use` what the parts of an `Aloft` bear when she leans that far: the wind presses less, but the weight aloft hangs to one side.

**One like the *Enterprize*,** all 185 m2 of sail set and the wind from the side:

| Wind, knots | Lean, degrees | Mast, share of its strength if she stayed upright | Leaning | Mast rotted to a shell of 10 mm, leaning |
|---|---|---|---|---|
| 10 | 3 | 12% | 13% | 48% |
| 20 | 13 | 20% | 22% | 59% |
| 25 | 20 | 27% | 28% | 67% |
| 30 | 28 | 34% | 35% | 81% |
| 35 | 38 | 50% | 43% | 101%: breaks |
| 38 and up | hatches under | 100% at about 46 | | |

- **A sound mast outlasts the ship.** It has used about 44% of its strength when her hatches go under, however much or little sail she carries, because what loads the mast is what it takes to lean her. Reefed to half her sail she stands 53 knots, and to a quarter 77.
- **A rotten one barely does not.** With 10 mm of sound wood left it breaks in about 35 knots, just before she would be lost, and any less wood or a sudden gust brings that down. (Before hemp's stretch was measured this said 22.)
- **Held against a real ship.** The [*Pride of Baltimore II*](https://www.academia.edu/9113461/), a topsail schooner of 186 tons, was measured at sea: her wind in knots, squared, over her lean in degrees came to 23 with nearly all sail set and 28 to 29 with less. This gives 32 for the *Enterprize*. Two different ships, so it shows only that the sort of answer is right; the *Concordia*, below, is a proper test. 28 knots was enough to bring the *Pride* to her greatest righting force; here it takes 38.
- **ASSUMED:** her metacentric height, 0.9 m, the figure that `research/keel-physics` assumes too; the middle of her sail 7.5 m above the middle of her side; hatches under at 45 degrees; a plain half wave for what rights her; 400 kg aloft; and all the sizes of the stage before. At 0.7 m of metacentric height the 38 knots become 33, and at 1.2 m, 44. Her stability book would settle most of this.
- **Published:** how the push falls as she leans (Wolfson Unit, wind tunnel), and 1.54 for the side push of the wind, used for the *Pride*.
- **Left out:** gusts, which the [Canadian rules for sail training ships](https://tc.gc.ca/eng/marinesafety/tp-tp13313-section-3-1955.htm) (seen in a search extract) say can tip a ship twice as hard as the steady wind; waves; rolling; water on deck; ballast that shifts.
- **Not for deciding whether a real ship is safe.**

## Stage 4i: squalls and rolling (`lib/squall.cap`)

A `Swaying` is the ship of the stage before, moving: `step(wind, slope, seconds)` rolls her on a moment, in any wind and on a sea that slopes to one side. It allocates nothing and takes about a microsecond, so a game can call it every frame. `squall_leans` and `drowns_in` run a gust through and give the most she leans, or the seconds until her hatches are under.

**One like the *Enterprize*,** all sail set, sailing in a steady 15 knots at 7 degrees when a gust strikes. Her greatest lean, in degrees:

| Gust, knots | If it were steady | All at once | Over 5 seconds | Over 15 seconds |
|---|---|---|---|---|
| 20 | 13 | 15 | 13 | 13 |
| 25 | 20 | 25 | 21 | 20 |
| 30 | 28 | 37 | 30 | 29 |
| 35 | 38 | hatches under | 41 | 40 |
| 40 | hatches under | hatches under | hatches under | hatches under |

**Seconds from a squall's striking until her hatches are under,** if it takes 5 seconds to rise:

| Sail set | 40 knots | 50 | 60 | 70 | 80 |
|---|---|---|---|---|---|
| All, 185 m2 | 5.3 | 3.9 | 3.2 | 2.8 | 2.6 |
| Half | not | 6.5 | 4.7 | 3.9 | 3.4 |
| A quarter | not | not | not | not | 5.2 |

- **A gust that builds over ten seconds or more does little more than a steady wind.** She rolls over and back in 4.6 seconds, so she keeps up with it. That is what the [Wolfson Unit found](https://www.researchgate.net/publication/44956021_Stability_Criteria_for_Sailing_Vessels) with models. Only a sudden one throws her further.
- **The original *Pride of Baltimore*** was lost in 1986 with [all but two sails being secured](https://www.ntsb.gov/safety/safety-recs/RecLetters/M87_7_8.pdf), laid on her side by a sudden gust put at 70 to 80 knots. She was nearly twice as heavy. Her righting curve could not be found in anything that opened, so she is **not** a test of this; but the seconds here are the seconds her crew spoke of.
- **Swell.** In a swell from the side that slopes 5 degrees, with no wind, she rolls 6 degrees if the crests come 10 seconds apart, and over 30 if they come every 5, near her own time. Setting all sail takes only 4 degrees off that.
- **Checked** against the same motion worked out by another method in finer steps: within 1 part in 1,000 on leans and on seconds.
- **Damping.** The water's share, 0.025, was measured on a yacht with her sail stowed. With all sail this ship has 0.039 in a calm, worked out from the sails' own sweep through the air; the yacht had 0.079 with hers up. A long keel should damp more than is allowed here.
- **ASSUMED:** all that the stage before assumes. The rule for her time to roll is fitted to big ships.
- **Left out:** the crew letting the sheets fly, the ship turning to or from the wind, water on deck or below, her sails or mast carrying away, and waves that break.
- **Not for deciding whether a real ship is safe, or how long anyone has.**

## Stage 4j: the crew, and a real loss (`lib/crew.cap`)

**Held against the *Concordia*.** The Canadian sail training ship was knocked down by a squall on 17 February 2010. [The official report](https://barbadosmaritime.org/wp-content/uploads/2020/01/Concordia.pdf) gives her weight, metacentric height, list, sail set and the angle of her greatest righting force. Those went into `heel.cap` as they stood; nothing was changed to suit.

| | `heel.cap` | The report |
|---|---|---|
| Wind that holds her at 10 degrees | 14.7 knots | seen in up to 18 to 20; reckoned 12 to 16 |
| At 23 degrees | 25 | filmed in 22 to 23 |
| The wind she could not stand | 34.6 | reckoned 27 to 37 |

- **The shape alone** needs no guess. By the report's own table, the wind that holds her at 8, 38 and 43 degrees over the wind at 28: out by 2.6% at the worst. At 63 degrees, where she was already lost, by 8%.
- **One figure is ASSUMED:** 14 m from the middle of her side to the middle of her sail. At 12 m the 25 knots become 27, and at 16 m, 23.4. The report itself allows a spread of a third in the push of the wind.
- This tests the leaning, not the timing: she stood at 23 degrees for two or three minutes before the last gust.

**The crew.** A `Crewed` ship lets her sheets fly, turns into the wind, or both, so long after the squall strikes. `can_wait` is the longest they may leave it. For one like the *Enterprize*, all sail set in 15 knots:

| Squall, knots | Rises in 5 seconds: let fly | Turn to the wind | Rises in 20 seconds: let fly | Turn to the wind |
|---|---|---|---|---|
| 40 | 3.6 s | too late | 14.9 s | 13.3 s |
| 50 | 1.8 s | too late | 10.6 s | 7.9 s |
| 60 | 0.9 s | too late | 8.1 s | 4.9 s |
| 80 | too late | too late | 5.5 s | 1.5 s |

- **With a sudden squall nobody is quick enough.** With one that takes 20 seconds to build there is time, if someone is standing by the sheets. How fast the sheets run matters as much as when: at 60 knots, 2 seconds instead of 4 doubles the time to act, and 8 leaves none.
- Doing both is no better than letting fly, because loose sails have already lost nearly all their push.
- **Checked** against the same case worked out separately in finer steps: the longest wait within 2%, the lean within 1%.
- **Measured:** the drag of flogging sails, 0.2, in a wind tunnel, head to wind.
- **ASSUMED:** 4 seconds for the sheets to run; 3 degrees of turn a second, which is brisk, from 60 degrees off the bow; no turning until the crew act; booms in the water at 35 degrees, after which nothing more runs; and all that the stages before assume of her.
- **Left out:** flogging sails striking people or carrying away, square sails, which cannot be let fly like this, and what the ship does once she is head to wind.
- **Not for deciding what a real crew should do, or how long they have.**

## Stage 4k: brick walls (`lib/wall.cap`)

`brickwork_least` and `brickwork_most` give what a wall of this brick in this mortar bears pressed; `brickwork_squeezed` how it gives way; `edge_presses` the pressure under a load off its middle. A `Wall` stands free, or is held at its top by a floor: `cracks_at()` is the wind pressure that cracks it, `rocks_at()` what it still stands once cracked, `falls_at()` what brings it down, and the `shove_` three are the same for a push along a line.

**A cracked wall is not a fallen one.** It rocks on its edges and its own weight rights it. With enough floor and roof on top it stands more cracked than it took to crack it.

**Held against real walls.** Doherty pushed over small walls in [Adelaide](https://web4.library.adelaide.edu.au/dspace/bitstream/2440/19728/10/02whole.pdf), 1.5 m high, 50 and 110 mm thick, whole and cracked, with and without a load on top. On his fifteen pushes this is 2% low on average and 24% out at the worst. The 0.83 it uses for a cracked wall came from other people's tests, of [six full-size walls](https://doi.org/10.1016/j.engstruct.2013.10.006). His table was read by machine from a poor scan; the walls' length, 0.95 m, is worked back from his own figures; and the limits of these two checks, a quarter and a twentieth, were set once the answer was known.

**In old buildings it does worse.** Three plastered walls [pushed in New Zealand](https://drmc.library.adelaide.edu.au/dspace/bitstream/2440/91068/2/hdl_91068.pdf), Pa:

| Wall | Cracks, ours | Measured | Stands cracked, ours | Measured |
|---|---|---|---|---|
| 150 mm, 3.3 m high | 182 | 500 | 321 | 180 |
| 270 mm, 2.7 m | 820 | 2500 | 1306 | 900 |
| 255 mm, 4.0 m | 3494 | 3200 | 921 | 600 |

Once cracked, ours are 45 to 78% too strong. The thickness includes the plaster, which is weak at the edge where the wall rocks: take the brick alone.

**Garden walls,** in lime mortar, as high as [British guidance](https://gov.wales/building-regulations-fences-gates-and-garden-walls) allows where it is least windy. The wind, knots, that brings down the middle of a long one:

| Thick, high | Sound | Cracked along its foot | And 70 mm out of plumb |
|---|---|---|---|
| 103 mm, 0.53 m | 114 | 37 | 16 |
| 215 mm, 1.45 m | 89 | 46 | 36 |
| 328 mm, 2.40 m | 85 | 55 | 47 |

So a crack along the foot, which hardly shows, halves the wind it stands or worse. Near its ends the wind presses up to 1.75 times as hard.

- **Crushing strength.** The two rules lie as much as twice apart. Three of four real walls fell between them and the fourth 6% above the higher. The wall in lime may be one of those the higher rule was fitted to.
- **ASSUMED:** 0.83 for a wall standing free; and 1.2 for the push on the middle of one and 2.1 at an end, by [a worked example](https://infoacier.be/images/Steel-Buildings-in-Europe/MSB03/43) of Eurocode 1 for a long parapet, seen in a search extract.
- **Stiffness** from strength is a poor guide: 250 to 1,100 times in the tests it comes from, and for the Delft brickwork in this library, which was measured, it is nearly twice too stiff.
- **Left out:** the help a wall gets from its corners and cross walls, which can be great; gusts too short to push it right over; piers; earthquakes; wet, frost and roots.
- **Not for deciding whether a real wall is safe.**

## Stage 4l: arches (`lib/arch.cap`)

An `Arch` is a ring of brick or stone, part of a circle, with whatever earth or other weight lies on it. `bears()` is the load that brings it down, wherever along it that is put; `opens_at` the four places where it opens as it folds; `thinnest` the least thickness that stands. It is for setting up and not for a physics step: an answer takes some 10 to 100 thousandths of a second.

**How it works.** Stones that only press on each other fall when the arch has opened at four places and folds there. Every likely set of four is tried and the easiest wins. The weaker the stone, the further in from the edge it must bear, which makes the ring thinner than it looks.

**Checked** against a general solver, written separately: within 0.03% for ordinary arches, and 2% for ones so stout that they crush before they fold. Tried on 1,200 arches in a separate copy, the way of searching missed 3, one of them by 8%. Half a circle stands by itself from 0.1075 of its radius, as [is known](https://research.aston.ac.uk/en/publications/the-effect-of-stereotomy-on-the-shape-of-the-thrust-line-and-the-).

**Held against real arches, loaded until they fell:**

| Arch | Ours | Measured |
|---|---|---|
| [A plastic model](https://eprints.whiterose.ac.uk/id/eprint/78781/1/Callaway_et_al_2012.pdf), 0.38 m span, bagged sand on it | 80 N | 104 to 107 N |
| [Brick, Liverpool](https://livrepository.liverpool.ac.uk/3175684/1/DX173949.pdf), 4 m, weights on it | 103 kN | 117 kN |
| [Prestwood Bridge](https://comptes-rendus.academie-sciences.fr/mecanique/item/10.1016/j.crme.2007.10.014.pdf), Staffordshire, 6.55 m, under earth | 111 kN | 228 kN |
| [Bolton 3-1](https://arxiv.org/pdf/2202.06288), 3 m, under stone fill, with side walls | 226 kN | 540 kN |

**Every one bore more than this says,** the bridges twice as much and more, because there the earth only weighs on the arch and spreads the load. The check allows up to twice for the first two and three times for the others, limits set once the answers were known.

**Earth that pushes back.** As an arch folds, its far side swings out into the earth, and the earth resists. Set `pushes` from the earth's angle of friction with `earth_pushes`, and it does so wherever a piece of the arch swings into it, and nowhere else:

| Arch, and its earth | Ours, earth only weighing | Ours, pushing back | Measured |
|---|---|---|---|
| The model, sand of 43.8 degrees, loaded on the arch | 80 N | 109 N | 141 N |
| The same, loaded through the sand | 110 N | 152 N | 181 N |
| Prestwood Bridge, earth taken as 37 degrees | 111 kN | 154 kN | 228 kN |
| Bolton 3-1, broken stone of 60 degrees | 226 kN | 490 kN | 540 kN |

It is still on the safe side, by 9 to 32%. `earth_pushes` gives **a third** of what the textbook rule (Rankine's) allows. That is what fitted Bolton's own analysis of this same bridge, so Bolton is no test of it; the other three are. The model bore nearer two thirds, and with the whole of the rule would come out 18 to 29% too strong. Prestwood's earth was probably a little sticky, which is left out. Against the general solver, 47 random buried arches agree within 0.3%, and four with stone that crushes within 0.4%.

**Lime brickwork,** a quarter as high as it is wide, loaded a quarter of the way along, kN on each metre of its breadth:

| Span | One brick thick | And half a metre of earth over it | Half a brick thick | Thinnest that stands by itself |
|---|---|---|---|---|
| 1 m | 332 | 640 | 4.4 | 9 mm |
| 2 m | 20 | 132 | 2.0 | 18 mm |
| 3 m | 11 | 56 | 1.7 | 27 mm |
| 4 m | 8.7 | 42 | 1.5 | 36 mm |
| 6 m | 7.3 | 34 | 1.3 | 55 mm |

Weight on an arch makes it stronger. A thin arch that stands easily by itself comes down under two people on each metre of it, off to one side.

- **ASSUMED:** for the Liverpool arch, its 42 kN of weights spread evenly, 2,000 kg/m3 and 10 MPa; for Bolton, both densities, 20 MPa and the breadth of the load. The model has sand all over here, and had it on the far side only. The Liverpool figures were seen only in a search extract. The thrust at a hinge is taken as its sideways part and half the whole weight.
- **Left out:** feet that spread, which is what brings many old arches down; sticky earth, and the stiffness of side walls; stones that slide; rings that part from each other; the pull of the mortar; pointed and flat arches.
- **Not for deciding whether a real arch is safe.**

## Stage 4m: chimneys (`lib/chimney.cap`)

A `Chimney`, square or round, is built in parts from the top down, each with its own taper and wall. For the foot of each part it says what wind cracks it, what it still stands cracked and what brings it down; `weakest()` is the joint that goes first. It can lean. `steady_at` is Rankine's rule of about 1860 for one that is safe.

**Checked** against sums worked separately, slice by slice: within 0.01%.

**Against Rankine.** He worked out the greatest wind held safe at the joints of Tennant's chimney at St Rollox in Glasgow, 133 m high, built in 1842:

| Joint, from the top | Ours, pounds a square foot | Rankine |
|---|---|---|
| second | 53.7 | 55 |
| third | 56.7 | 57 |
| fourth | 61.7 | 63 |

The sizes and his figures are in [Tall Chimney Construction](https://distantreader.org/stacks/trust/uc2/uc2_ark+=13960=t4sj1cb0z.txt), 1885, badly scanned, and again in [a later book](https://upload.wikimedia.org/wikipedia/commons/1/18/Chimney_design_and_theory_-_a_book_for_engineers_and_architects_(IA_gri_33125000622684).pdf) seen in a search extract. The first and last joints could not be read, so they are not claimed. This tests one sum against another, not against a fall.

**Against what happened.** A gale in 1859 bent Townsend's chimney in Glasgow, 138 m high, 2.4 m out at the top, and it stood till it was sawn straight. Here, with an even taper assumed, it stands too, and would not fall by itself until 8.7 m out. In a gale of 1873 two mill chimneys in Sheffield, 116 and 120 feet high, broke about half way up; here too, one broad at the foot is weakest half way, where its wall thins. Neither is a close test. **No chimney of known size that was blown down in a wind of known speed was found.**

**A house's chimney** in lime mortar, half a brick thick round one flue, 560 mm square. The wind, knots, that brings it down:

| Above the roof | Sound | Cracked at the roof | And leaning 100 mm | The shake that rocks it, cracked, as a share of its weight |
|---|---|---|---|---|
| 1.0 m | 282 | 104 | 92 | 0.46 |
| 1.5 m | 192 | 85 | 75 | 0.31 |
| 2.0 m | 146 | 73 | 65 | 0.23 |
| 2.5 m | 119 | 66 | 58 | 0.18 |

- **The wind's push:** 0.67 on a round one, [measured on a power station's chimney](https://nvlpubs.nist.gov/nistpubs/jres/5/jresv5n3p653_a2b.pdf). 1.4 on a square one is ASSUMED.
- **ASSUMED:** that a cracked chimney stands 0.83 of what two stiff blocks would, as walls do; and one wind from foot to top, though it blows harder higher up.
- **Left out:** swaying in time with the wind, which brings down tall ones; heat, soot and frost, which rot the mortar from inside; the flue's lining; iron bands; feet that sink; and how an earthquake throws one about.
- **Not for deciding whether a real chimney is safe.**

## Stage 4n: damp and frost in brick (`lib/damp.cap`)

`damp_climbs` says how high damp from wet ground stands in a wall in the end, `damp_moves` where it has got to after so many days, up or down, and `damp_drinks` how much water passes through. `wet_brickwork` is what soaked brick and mortar keep of their strength; `frost_bites`, `frost_rate` and `frost_leaves` what frost does. A `Wall` now has `raked`, how deep its joints have washed out from each side.

**Rising damp** by [Hall and Hoff's rule](https://aecb.net/wp-content/uploads/2024/11/Rising-Damp-Capillary-Rise-Dynamics-in-Walls-Hall-and-Hoff-2007-RSoc-2.pdf): it stops where the water drawn up is all dried off the faces. Their own examples come out within 0.2%, and the rise day by day agrees with a separate working. In the end it stands, mm:

| Wall | Dries as in the open, British average | A quarter as fast | A twentieth, painted on both sides (a guess) |
|---|---|---|---|
| 110 mm | 511 | 995 | 2086 |
| 230 mm | 730 | 1406 | 2865 |
| 350 mm | 893 | 1704 | 3399 |
| 600 mm | 1152 | 2168 | 4179 |

So a thicker wall is damp higher, and sealing the faces drives the damp up. A 150 mm wall in the open is nine tenths of the way there in 17 days; the time goes up with the thickness and with slower drying, so a thick or sheltered one takes months.

**Wet and frozen.** Soaked brickwork keeps about 0.81 of its strength by this, where [four walls](https://pmc.ncbi.nlm.nih.gov/articles/PMC12877167) kept 0.64 to 0.94. Frost hurts brick only when its pores are full enough: [0.25 and 0.30](https://web.ornl.gov/sci/buildings/conf-archive/2010%20B11%20papers/203_Mensinga.pdf) for two old Canadian bricks, 0.87 for a modern one. After [55 hard frosts](https://pmc.ncbi.nlm.nih.gov/articles/PMC8911964) a grey Chinese brick had lost 18 to 31% of its strength, by how wet it was; the rule here is fitted to that and is not tested on anything else. In [another test](https://www.mdpi.com/1996-1073/12/8/1464) 25 frosts in water took 14 to 27% from four bricks, and 6 to 11% from the bond with the mortar.

**A garden wall** in lime, 215 mm thick and 1.45 m high. The wind, knots:

| | Cracks it | Brings it down once cracked |
|---|---|---|
| As built | 89 | 46 |
| Its foot soaked | 83 | 46 |
| And frozen hard 100 times | 71 | 46 |
| 200 times | 61 | 45 |
| And its joints washed out 20 mm on each side | 51 | 40 |
| 40 mm | 41 | 35 |

Damp and frost spoil the glue, not the weight: they make a wall crack sooner, but once cracked it stands as it did. Joints that wash out narrow the foot it rocks on, and that does bring it down.

- **ASSUMED:** each frost takes the same share of what is left, up to 200 from tests of 25 and 55; the bond wet, 0.85, seen in a search extract; ground that is always wet.
- **Crude:** a laboratory's frost, -12 to -20 degrees and thawed in water, is far harder than a winter night's, so 200 of these is not 200 nights. In one test walls in lime stood 50 frosts with no harm at all (seen in a search extract). Mortar joints hold damp back, which the one figure for the wall hides. San Bernardo in Rome, 4 m thick, was wet to 5.3 m: the rule gives that with the water's weight left out, as its authors worked it, and 4.1 m with it.
- **Left out:** salts, which do as much harm as frost; rain blown on the face; how fast joints wash out, for which no measured rate was found; the face of a brick flaking off.
- **Not for deciding what is wrong with a real wall.**

## Stage 4o: rot in timber (`lib/rot.cap`)

`rot_in_ground` and `rot_in_air` say how fast rot goes in, mm a year, by the timber's class, the place and how the piece sits; `rot_deep` how deep it is after so many years and `rot_reaches` how long it takes. `rot_class` knows the class of this library's timbers. For a world with weather, `rot_day` is what one day adds, by the wood's own moisture and warmth. `rot_softens` is what wood still bears when rot has taken some of its weight.

**From Australian tests.** CSIRO left stakes of heartwood in the ground at five places for [35 years](https://fwpa.com.au/wp-content/uploads/2013/04/ManualNo3-IG-Decay.pdf), one of them Mulgrave in Melbourne. Their rule is used here; 19 of the 20 measured rates are within twice of it, and it is 7% high on average. It was fitted to those stakes.

**Against fences.** In [eleven Melbourne fences](https://fwpa.com.au/wp-content/uploads/2013/04/ManualNo4-AG-decay.pdf) 13 to 37 years old, seven rails and four posts out of their longer tables, nine had rotted to within twice of what the rule says; the other two were a quarter as deep. The printed equations came through garbled, and the two rates used for these fences were worked back from the manual's own answers, so this shows that the shape was read rightly, to 0.3 mm, and how far real fences stray.

**A square post of heartwood,** 100 mm across, in the ground in Melbourne:

| Class, and timbers of it in this library | Deep on each face after 10 years | 20 | 40 | Years until it has lost half its strength in bending |
|---|---|---|---|---|
| 1: grey ironbark | 0.7 mm | 2.8 | 10 | 41 |
| 2: jarrah, red gum, spotted gum, redwood | 2.9 | 10 | 26 | 20 |
| 3: Huon pine | 7.1 | 20 | 45 | 13 |
| 4: Oregon, hoop pine, white oak | 17 | 39 | gone | 7 |

**Out of the ground,** where rain lies between two pieces laid flat together, years until rot is 10 mm deep:

| Class above ground | Bare | Painted, or with a nail through it |
|---|---|---|
| 1 | 45 | 23 |
| 2 | 36 | 19 |
| 3 | 21 | 11 |
| 4 | 11 | 6 |

Paint makes it rot twice as fast there, by their figures: it holds the water in.

**Soft before it looks bad.** Wood with brown rot has lost half its strength when only 7% of its weight has gone.

- **ASSUMED:** what has rotted bears nothing and what has not is sound; rot comes from every face alike. In thick posts it often starts in the middle, which is left out.
- **Second hand:** the strength of rotten wood was seen only in a search extract. The day by day rule is European, for spruce, and is held here only against a separate working, not against any timber.
- **Left out:** termites; salt water and the worms in it, so none of this is for a ship's bottom; treated pine; decks and hulls, where fresh water is trapped (stage 4q); Baltic pine and regrowth timbers, which the standard does not list.
- **Not for deciding whether a real post or pole is safe.**

## Stage 4p: shipworm (`lib/worm.cap`)

`worm_rate` says how fast shipworm and gribble eat into timber in the sea, by its class, the coast, the salt, the surf and whether another timber touches it; `worm_deep`, `worm_reaches` and `worm_into`, for a log with its sapwood on, turn that into a depth or a time. `worm_class` knows this library's timbers. `worm_grows` is how much longer one worm's burrow gets in a day, and `copper_lasts` how long copper keeps them out.

**Against real piles.** The rule is [CSIRO's](https://fwpa.com.au/wp-content/uploads/2013/04/ManualNo7-MarineBorerAttack.pdf), and its appendix lists piles that were measured: 34 of them are used here, most from Melbourne, some 70 years old. This gives back the manual's own worked depths for all 34 within 2.4 mm. The piles themselves:

- 23 of 34 were eaten to within twice, or half, of what it says.
- On average it says half as deep again as was found, which is the safe side.
- Six were eaten deeper than it says by a fifth or more, the worst 175 mm where it says 96: right through.

**Bare heartwood in the sea,** sheltered, years until it is eaten 25 mm deep:

| Class, and timbers of it in this library | Hobart | Melbourne | Sydney | Brisbane |
|---|---|---|---|---|
| 1: turpentine (not in the library) | 34 | 27 | 11 | 6.6 |
| 2: river red gum | 23 | 18 | 3.4 | 1.3 |
| 3: jarrah, grey ironbark | 12 | 9.9 | 1.7 | 0.7 |
| 4: Oregon, Huon pine, spotted gum, hoop pine, redwood, white oak | 2.9 | 2.1 | 0.5 | 0.3 |

**One worm** in good water would be 247 mm long after four and a half months; the longest found at Rotterdam was 368 mm. None bores below 5 degrees or in nearly fresh water.

- **ASSUMED:** none in fresh water; straight lines between the limits of warmth and salt, and none at 35 degrees; that HMS *Victory*'s 20 years was for 28 ounce copper, and that copper lasts by its thickness.
- **It is a rule for piles, not ships.** A pile stands still, and is eaten worst between the tides. A hull is painted, moves, and is hauled out. For her this is what would happen to a bare plank left in the water.
- **Crude:** all borers are counted as one. The hollow a worm leaves is mostly inside, with little to see at the face, and here it is only a depth. The table was read by machine; rows with no clear figure and small sawn pieces were left out. One source puts grey ironbark in class 3 and the manual's own pile of it in class 2.
- **Left out:** how long fresh water or drying out takes to kill them, which was found only as "a few days" below 5 parts of salt; treated timber; paint; copper eating the iron near it.
- **Not for deciding whether a real pile or hull is sound.**

## Stage 4q: fresh water trapped in a deck or a joint (`lib/trapped.cap`)

A `Nook` is a place in a timber that holds water. Give it each day's rain, damp and warmth and it says how wet the wood is (`moist`) and how much rot it has had so far (`dose`), using stage 4o's rule for one day. `rot_rating` turns that into the 0 to 4 scale that test fields use, and `first_rot_in` into years. `Seasons` makes weather to try it with, from an almanac's monthly figures; `melbourne_seasons` has Melbourne's.

The wood follows the damp of the air. Rain on it makes it [1.8 times as wet](https://mdpi.com/1999-4907/11/5/510) for a while. What the joint holds comes on top: [1 point a wet day](https://mdpi.com/1999-4907/12/6/721) where the water lies on the side of the grain, 3 where it lies on the end, and 0.07 of it gone each dry day.

**How fast a joint dries depends on the timber.** For two layers of boards lying flat, `SPRUCE_LAYERS` and `PINE_SAP_LAYERS` are set so that the wood is wet, 25% or more, on as many days as [was measured in Hannover](https://www.mdpi.com/1999-4907/14/7/1460): 67 in 100 for spruce, 95 for pine sapwood. They were set by those wet days alone, never by any rot.

**Then held against boards that rotted,** [in the open in four towns](https://d-nb.info/121102945X/34). None of these figures for rot was used to set anything. Steps lost a year on the scale of 0, sound, to 4, fallen apart:

| Two layers of | Measured | This says |
|---|---|---|
| Spruce, Bergen | 0.44 | 0.44 |
| Spruce, Oslo | 0.35 | 0.33 |
| Pine sapwood, Hannover | 0.33 | 0.44 |
| Pine sapwood, Borås | 0.52 | 0.38 |
| Spruce, Borås | 0.80 | 0.39 |
| Spruce, Hannover | 1.44 | 0.15 |

**Hannover's spruce is a miss that wetness cannot mend.** Were it as wet as rot likes best every day of the year, the published curve that turns wet days into rot would still give 0.58 there. The rot itself was quicker than the curve knows of, and why is not known: the people who measured it give no reason. `FASTEST_SEEN` holds the 1.44, for anyone who wants the safe side: gone in three years.

**Against another rule, in Melbourne:** [CSIRO's](https://fwpa.com.au/wp-content/uploads/2013/04/ManualNo12-EqsTimberLife.pdf), made from Australian joints, has rot showing after 5.4 years in the least lasting timbers, two pieces laid flat together. This says 6.4 for spruce.

**Against timber in real weather, month by month.** In [Madrid](https://materconstrucc.revistas.csic.es/index.php/materconstrucc/article/download/2316/3120?inline=1) the moisture of a pine post and a beam was logged for three years, with the rain, warmth and damp of each month. Nothing here was set by it. How far out this is on average, in per cent of moisture, over 35 of those months:

| Timber | Taken as | Out by |
|---|---|---|
| Post under the eaves, out of the rain | following the air at once | 1.4 |
| | following it slowly, 15 mm in | 1.1 |
| Beam in the rain | a thin board | 5.7 |
| | a joint that holds water | 3.4 |

So timber that stays out of the rain is told well, and a thick beam in the rain is better taken as a joint than as a board: as a board it is made far too dry. A thin deck board in Hannover goes the other way: 14 days in 100 at 25% here, by a separate working, where 5 were measured for spruce.

**Thick timber follows the air slowly.** `follows_air` says how much of the way it goes in a day, for a place so many metres in: 42 days for two thirds of the way at 20 mm, and three years at 100 mm. Put it in a nook's `slow`. How deep Madrid's gauges sat was not found: from 10 to 20 mm in the match is nearer than with no lag, and at the middle of the post, 35 mm, it is further off.

**The ends of timbers** were held against a [bridge guide](https://puentesmodulares.cl/wp-content/uploads/2019/10/5-Durable-Timber-Bridges-Pousette-A.-et-al-Aalto-University-James-Waker-USA.-2017-1.pdf) whose figures come from joints measured for two years: 1.5 times the rot of a plain board with some air at the end, 2.0 with none. This gives 1.7 on average over the four towns, but from 1.3 in Bergen to 2.4 in Hannover. No daily moisture of a timber's end was found to hold it against.

**What it is for:** showing which of two places in a ship rots first, and what a leak or shutting a space up does. Spruce in Melbourne's weather:

| How it lies | Wet on average | Days a year that rot can grow | Years to first rot |
|---|---|---|---|
| Bare board in the rain | 16% | 18 | over 50 |
| Two boards laid flat, in the rain | 23% | 108 | 6.9 |
| End of a timber, in the rain | 28% | 209 | 3.2 |
| End of a timber under a leaking seam, as the head of a frame | 25% | 172 | 4.4 |
| The same, half as much water getting in | 19% | 30 | 33 |
| The same leak, drying twice as fast | 19% | 43 | 21 |
| The same leak, shut in and drying half as fast | 37% | 333 | 1.8 |

Larch would take 3.1 times as long and oak 5.9. The drying for the ends of timbers is the joints paper's. Eight different lots of made weather give 3.5 to 4.3 years for the leaking seam. The order fits where the US Forest Service says boats [rot most readily](https://research.fs.usda.gov/download/treesearch/7140.pdf): frame heads, stems and transoms, which rain reaches from above (seen in a search extract).

- **ASSUMED:** the air inside a ship is as warm and damp as outside; half the leak is half the wet; wood dries evenly after rain; the damp at 9 in the morning does for the day; the four towns' boards were five years out.
- **Not measured in any ship.** How fast a closed space dries is a number to give it (`dries`); half and twice are what-ifs. No figures were found for moisture in a ship's frames month by month. The US Forest Service has measured some in *Wapama* and *USS Constitution*, but those reports could not be read here.
- **Crude weather:** wet days come by chance and do not run together as real ones do, and wet and fine days are as damp and as warm as each other. The three Scandinavian towns' damp comes out of a model and looks high, which helps this rule there.
- **Left out:** sea water washing the deck, sweating on cold planks, paint, and rot spreading from piece to piece. Salt is stage 4r.
- **Not for deciding whether a real deck or frame is sound.**

## Stage 4r: salt in timber (`lib/salt.cap`)

Ships' frames were once [packed with rock salt](https://archive.org/stream/CAT10507885/CAT10507885_djvu.txt) against rot. `brine` is how strong the brine is in wood with so much salt and so much moisture, `brine_holds` how tightly it holds its water, and `salt_slows` the share of its usual rate that rot goes at. `salt_needed` is the least salt that stops it, `sea_salts` what a soaking in the sea leaves, and `salt_draws` how much moisture salt takes from damp air. A `Nook` of stage 4q has `salt`, and `washes` for the share of it that each wet day carries off.

Rot fungi stop when water is held too tightly for them. For table salt that was [measured](https://www.academia.edu/32534605/Modelling_the_effect_of_temperature_water_activity_and_pH_on_the_growth_of_Serpula_lacrymans) on the dry rot fungus: none below 0.963, where fresh water is 1. That is 6.5 grams of salt to 100 of water.

| Moisture | Salt that stops rot, of the dry wood | In a cubic metre of a timber of 600 kg |
|---|---|---|
| 30% | 2.0% | 12 kg |
| 65% | 4.2% | 25 kg |
| 100% | 6.5% | 39 kg |

**Against salted timber.** [Eucalypt soaked in table salt](https://revistas.ufpr.br/floresta/article/download/63956/40654/288508), 2.4% of its weight, was left 16 weeks on a brown rot fungus. It lost 0.24 of what the same wood lost without salt. This says 0.15 at 50% moisture and 0.33 at 60%. Nothing was fitted, but how wet the wood was is not known, and from 40 to 80% this runs from 0.01 to 0.61, so it is a weak test. The other eucalypt in that trial hardly rots, and lost more with salt than without: 4.2% against 2.2.

**What it means in a ship.** The end of a spruce timber under a leaking deck seam in Melbourne, years to first rot, on average over eight lots of made weather:

| Salt in it to begin with | Washed out each wet day | Years |
|---|---|---|
| None | | 4.3 |
| 1% | none | 6.5 |
| 2% | none | 63 |
| 3.6%, as soaked right through by the sea | none | over 100 |
| 3.6% | 0.1% of it | 19 |
| 3.6% | 0.3% | 9.1 |
| 3.6% | 1% | 5.6 |
| 8% | 1% | 6.4 |

So what counts is keeping the salt there, not how much there was at first. Sea water by itself only slows rot, to 0.44 of the usual; the brine grows strong enough to stop it as the wood dries.

**The price.** In air damper than 0.753, salt draws water: 5% of it adds 21 points of moisture at 0.85 and 57 at 0.95. That brine will not feed rot, but it lies against the iron.

**A real boat.** Five pieces of wood round the nails of an old one, *Peggy* on the Isle of Man, [held 0.29 to 0.93% of chloride](https://manxnationalheritage.im/wp-content/uploads/2021/04/Peggy-Analaytical-Report.pdf), which is 0.5 to 1.5% if it was all table salt. By this, even the saltiest is protected only up to about 24% moisture, where rot hardly starts anyway: above that it is slowed, and less the wetter it gets.

- **ASSUMED:** all the salt is dissolved in all the water, evenly through the wood; rot goes as the fungus grows; every rot fungus is like the one measured. Twelve others stopped at much the same point, 0.968 (seen in a search extract).
- **Not known:** how fast rain washes salt out of a joint. The shares above are what-ifs. Rock salt packed between frames is made good as it dissolves, which is as if none were washed out.
- **Left out:** the harm salt does to wood itself as it dries to crystals, how fast it rusts bolts (stage 4s), and other salts. Crude lake salt [did not protect bamboo](https://www.sciencedirect.com/science/article/pii/S2773139124000375).
- **Not for deciding how to treat a real ship.**

## Stage 4s: iron rusting in timber (`lib/rust.cap`)

A `Rust` follows a nail or bolt day by day: give it how wet the wood is (`moist`, from a `Nook` of stage 4q) and `deep` is how far the rust has gone, in thousandths of a millimetre. `rust_deep` does it at one go for wood that stays as wet as it is. `pin_left` is what is left of the bolt, for `bolt_bears` of `lib/fasten.cap`, and `pin_share` its strength when pulled. `timber_sour` is how sour a timber is, which is what eats iron.

The rule is [CSIRO's](https://www.fwpa.com.au/wp-content/uploads/2013/04/ManualNo6-EmbeddedCorrosion.pdf): no rust in wood under 15% moisture, the most at 20%, and more the sourer the timber. Jarrah is among the sourest.

**How it goes on is disputed.** CSIRO has rust slow down with the years (`SLOWING`). An American [test of 17 years](https://cdn.intechopen.com/pdfs/46241.pdf) found it steady (`STEADY`). Take them as the least and the most, in fresh water.

| Held against | Measured | This says |
|---|---|---|
| 11 laboratory tests in wet timber, 120 days, which the rule was fitted to | | 8 within twice; 29% high on average |
| 20 years in timber at 20% moisture | 120 | 71 slowing, 365 steady |
| 26 nails under eaves and floors at five places, in a year | 2.3 on average | 6.9 |

(Thousandths of a millimetre.) So for nails out of the rain it says three times too much, and 19 of the 26 rusted less than half what it says; none rusted twice what it says. CSIRO's manual cuts its figures to match those nails, but cut so they would give 11 for the twenty years, where 120 was measured. They are left uncut.

**A 20 mm bolt** holding a jarrah plank to the head of a jarrah frame, Melbourne:

| How it lies | Years | Bolt left | Pulled, share of its strength | Pushed sideways |
|---|---|---|---|---|
| Dry, below deck | 50 | 19.8 mm | 98% | 99% |
| Under a leaking seam, fresh water | 10 | 19.2 | 92% | 94% |
| | 30 | 17.5 | 77% | 84% |
| | 50 | 15.9 | 63% | 73% |
| As if open to the sea: a ceiling | 30 | 14 | 49% | 58% |
| | 50 | 10 | 25% | 31% |

The first four rows are at the steady rate, the most it is likely to be. Slowing, the leaking seam takes only 0.29 mm off each side in 50 years.

- **Not known: what salt does.** No measurement was found of iron in salty timber. The ceiling is iron lying in the open sea, a tenth of a millimetre a year on [old wrecks](https://www.frontiersin.org/journals/marine-science/articles/10.3389/fmars.2016.00038/full), and that a bolt in timber never goes faster is ASSUMED.
- **ASSUMED:** rust eats evenly all round and along. Real bolts waste most in places, often where two timbers meet, and that is where they break.
- **Second hand:** the twenty years at 20% moisture, and the figure for wrecks, were seen only in search extracts. How sour river red gum is goes by CSIRO's rule for eucalypts not tested; white oak, redwood and Baltic pine by its rule for other timbers.
- **Left out:** the wood that rusting iron spoils round it; copper or bronze touching iron, which eats it far faster (stage 4t); zinc coats (stage 4y); treated timber; stainless steel.
- **Not for deciding whether a real fastening is sound.**

## Stage 4t: copper touching iron (`lib/copper.cap`)

`copper_speeds` is how many times faster iron goes in the sea when copper is joined to it, by the copper's area over the iron's. `copper_round` is how much copper there is round the head of a bolt, `head_gone` the years until the head is eaten away, and `iron_guards` how much of the copper's own wasting a piece of iron saves.

Copper gathers the air dissolved in the water and the iron pays for it, so the iron goes faster in proportion to the copper. One test sets the rule: [equal areas](https://skb.se/upload/publications/pdf/TR-05-06.pdf) go three times as fast as steel alone. The rest are held against it:

| Joined to steel, times its area | Measured, mm a year | This says |
|---|---|---|
| Copper, 0.1 | 0.11 | 0.11 |
| Copper, 10 | 6.7 | 1.9 |
| [Stainless steel](https://worldstainless.org/wp-content/uploads/2025/02/Contact_with_Other_EN.pdf), 1 | 0.31 | 0.27 |
| Stainless steel, 4 | 0.75 | 0.81 |
| Stainless steel, 10 | 2.1 | 1.9 |
| Copper, 7.3, [in wet clay](https://iopscience.iop.org/article/10.1149/1945-7111/ae89ec) | 0.58 | 1.4 |
| Copper, 24, in wet clay | 0.86 | 4.4 |

So in open water it is close for four of five, and more than three times too slow for the other. In wet clay, where air comes slowly, it is two to five times too fast. It is not for a bolt's shank inside timber.

**A coppered ship.** A 25 mm iron bolt under copper sheathing, its head 12 mm thick:

| Copper that counts, all round, within | Years until the head is gone |
|---|---|
| None | 120 |
| 10 mm | 22 |
| 25 mm | 7.1 |
| 50 mm | 2.4 |
| 100 mm | 0.75 |

How far off copper still counts was not found measured, and everything hangs on it. What happened fits 25 to 100 mm: HMS *Alarm*'s iron was [found corroded](https://navalmarinearchive.com/research/pdf/copper_sheathing_staniforth.pdf) after two years, and *Ramillies* and *Centaur*, of a fleet coppered from about 1780, foundered in September 1782. No measure of any bolt was found, so this is a story that agrees, not a test.

**Iron saving copper.** Davy found in 1824 that iron or zinc of a 20th to a 110th of the copper's area [stopped its wasting](https://dev.gutenberg.org/files/45395/45395-h/45395-h.htm), and that less did less.

- **ASSUMED:** under a 110th, iron saves copper in proportion; steel in these tests stands for the wrought iron of a ship; the head is eaten evenly.
- **Not known:** what tests the stainless steel figures come from, in salt water at 35 degrees or in the North Sea: the table read does not say clearly.
- **Second hand:** Davy's figures were seen only in a search extract.
- **Left out:** paper, tar or lead between the two, which saved some of *Alarm*'s nails: set the copper to nought for a bolt well parted from it. Also fresh water, warmth, how fast the ship moves, and bronze or brass.
- **Not for deciding whether a real fastening is sound.**

## Stage 4u: one joint growing old (`lib/ageing.cap`)

A `Fastened` is one iron bolt through a plank into a frame. Give it each day's rain, damp and warmth: the wood gets wet (stage 4q), rots (4o) and may hold salt (4r), and the bolt rusts (4s). `bears` is what it bears pushed sideways, against `fresh`, what it bore new. `if_only_rot` and `if_only_rust` say which is to blame.

**What rot does to the wood round a bolt** is set by two tests. With [5% of its weight gone](https://link.springer.com/article/10.1007/s00107-026-02460-y) it bears 0.85 of what it did, and [past 20%](https://eprints.lib.hokudai.ac.jp/repo/huscap/all/76234/Manuscript20180511%20Table2018%20Figure1-11%20.pdf) only 0.07.

**Against rotten joints.** Nailed joints with 20% of the weight gone kept [about 0.6](https://link.springer.com/article/10.1007/s10086-016-1600-5) of the most they would carry. This gives 0.50, and nothing was set by it. The load at which the joint begins to give, which is what `bears` tells, is down to 0.35. The 0.50 is worked from that by the ratio that [bolted joints showed](https://link.springer.com/article/10.1007/s10086-008-0963-7). So it is on the weak side.

**A 50 mm plank on the 150 mm head of a frame, one 20 mm bolt, Melbourne.** Years until the joint bears half of what it did new, on average over eight lots of made weather:

| How it is kept | Jarrah | Oregon |
|---|---|---|
| Dry | over 100 | over 100 |
| Under a leaking deck seam | 34 | 10 |
| Half as much leaking in | over 100 | 64 |
| The leak, shut in and drying half as fast | 16 | 5 |
| The leak, and the bolt eaten as fast as in the open sea | 21 | 9 |

In fresh water it is mostly the wood that fails. After 30 years under the leak the jarrah joint bears 65% of new; had the wood only rotted it would bear 80%, and had the bolt only rusted, 82%. After 50 it bears 28%, against 41% and 70%. Only with salt at its worst does the bolt go first.

- **ASSUMED:** rot takes 7.5% of the wood's weight for each step of the test fields' scale; jarrah holds out 3.5 times as long as spruce and Oregon as long, from CSIRO's classes; the plank lies face down on the frame and the frame's end is under the bolt; both get the same leak.
- **All that the parts leave out is left out here.** Above all, spruce in Hannover rotted nearly ten times as fast as stage 4q says; what salt does to iron is a guess at its worst; and how fast a shut space dries is a what-if.
- **One bolt, not a ship.** A plank has many, and when one goes the rest take its share (stage 4v). Trenails are in stage 4z. Clenched nails, the hole working loose, and the pull of caulking are left out.
- **Second hand:** the 5% test, the nailed joints and the ratio for bolted ones were seen only in search extracts. All were on softwood with brown rot, not jarrah.
- **To compare one way of keeping a ship with another, not for dates,** and not for deciding whether a real joint is sound.

## Stage 4v: a row of bolts along a plank (`lib/row.cap`)

A `Row` is one plank bolted to a frame at each of up to 64 places and pulled along its length. `set` gives each bolt what it bears, how stiffly it holds and how loose it is in its hole, from a `Fastened` of stage 4u if it is old. `most` is the greatest pull the row bears, and `load` what each bolt bears then. `bolt_spring` is how stiffly a sound bolt holds, and `softer_by` what rot leaves of that.

Each bolt is a spring until it bears all that it can; then it slips on, bearing the same, until it has slipped too far and gives out. The plank stretches between bolts, so those near the pull take the most.

**Against the American timber code.** While all the bolts are springs this must be the [code's rule for a group](https://www.pdhonline.com/courses/s166/s166content.pdf), and it is, for 2, 4, 8 and 12 bolts, to a part in ten thousand. That checks the working, not real planks: the tables of measured rows could not be read.

**A jarrah plank on ten frames,** half a metre apart, 50 years old, some of its joints under a leaking seam and down to 28% of new. What the plank bears, of what ten new bolts would:

| Its joints | A bolt gives out at 15 mm of slip | 5 mm | 2 mm |
|---|---|---|---|
| All dry | 98% | 98% | 64% |
| One wet, in the middle | 91 | 91 | 61 |
| Three wet, side by side | 77 | 77 | 54 |
| Five wet | 63 | 63 | 46 |
| All wet | 28 | 28 | 23 |
| Three wet, their bolts eaten by salt at its worst | 70 | 70 | 52 |
| All dry, every other bolt 1 mm loose | 98 | 94 | 60 |

- **A weak joint does not bring the others down,** if bolts can slip some millimetres before they give out. The plank loses what that joint lost and no more.
- **Brittle bolts cost far more than one rotten one.** If they give out at 2 mm, even a sound plank bears only two thirds of its bolts' sum, for the first goes before the last has taken up its share.
- **What a shared cause does is worse:** a leak along a whole seam weakens every joint under it, and then there are no strong neighbours.

- **Not known: how far a ship's bolt slips before it gives out.** In tests of [bolted timber](https://research.chalmers.se/publication/525380/file/525380_Fulltext.pdf) many slipped less than two or three times as far as when they first gave, and were a third to a quarter as stiff as the rule used here. By the rule's stiffness that is 2 to 3 mm; by the tests', some 7 to 13.
- **ASSUMED:** the frames are held still by the other planks; each bolt is in fresh wood, far enough from the next that the timber does not split between them, as it does when bolts are close; rust softens a joint as rot does.
- **Left out:** the plank itself parting; the grip of caulked seams; pulls to and fro, which loosen bolts (stage 4w has when they fail); trenails (stage 4zc has them beside bolts); a pull across the plank or off it.
- **Not for deciding whether a real plank is sound.**

## Stage 4w: a joint worked by the waves (`lib/waves.cap`)

`wood_gives` is how many times a load can be put on a bolted joint before the wood round the bolt gives, and `bolt_snaps` how many before the bolt breaks. A `Working` adds up how much of a joint's life is gone: `waves` for so many waves alike, `sea` for a sea of every size, few great and many small. Loads are shares of what the joint bears, from stage 4u, so the same waves tire a weaker joint faster.

**The wood** goes by the [European bridge code's rule](https://www.bfh.ch/dam/jcr:727819b5-bc88-4348-b386-4c71cbc79023/28-ictb2021-malo.pdf), made from Norwegian tests of 12 mm dowels. **The bolt** goes by [Portuguese tests](https://www.redalyc.org/journal/485/48564116007/html/) of 16 mm dowels between pine and concrete, which failed under light loads hundreds of times sooner than that rule allows.

| Held against | Measured | This says |
|---|---|---|
| How long it lasts at 0.6 of its strength, over 0.4, which sets the bolt's rule | 0.143 | 0.130 |
| At 0.8, over 0.4, which sets it too | 0.026 | 0.034 |
| At 0.2, not used to set anything | whole after 7 million | 57 million |
| Where failing passes [from wood to steel](https://www.neueholzbau.ch/files/pdf1/ictb2021-maurer_paper.pdf), not used: glued rods in ash | 10,000 to 100,000 times | 65,000 |

**A jarrah joint, 20 mm bolt, Melbourne:** years until it fails, by the worst wave she would meet in 100 million, as a share of what the joint bore new. The waves do not change as the joint weakens.

| Worst wave | Kept dry: at sea a tenth of the year | a third | always | Under a leaking seam: no waves but the worst | a tenth | a third | always |
|---|---|---|---|---|---|---|---|
| 0.2 | over 100 | over 100 | over 100 | 62 | 56 | 49 | 43 |
| 0.3 | over 100 | over 100 | 46 | 48 | 46 | 39 | 28 |
| 0.4 | over 100 | 44 | 15 | 42 | 39 | 27 | 13 |
| 0.5 | 59 | 19 | 7 | 38 | 31 | 15 | 6 |

It is nearly always the bolt that breaks, not the wood. How hard she is driven counts most: half as much load again is five times the wear.

- **How loose the joint works was not found measured,** so this says when it fails and not how much play it has before. What there is: joints at 0.6 of their strength were [two fifths softer](https://www.redalyc.org/journal/485/48564116007/html/) just before they failed, and at 0.4 no softer than new; a 12 mm dowel keeps some [0.2 mm of play](https://api.repository.cam.ac.uk/server/api/core/bitstreams/9d0980e6-156c-4102-8292-088529c6b044/content) after one load of 0.4. Play can be given to a `Row` of stage 4v by hand.
- **The bolt's life is the longest it is likely to be.** The tests as read give only that all at 0.6 failed before 100,000 times; that bound is used as if it were the life.
- **ASSUMED:** a ship's iron bolt tires as those steel dowels did, and pushed both ways as when pushed one, by its whole swing; damage adds up in any order (Miner); 4.4 million waves in a year always at sea, which is for [ships of today](https://safety4sea.com/wp-content/uploads/2016/06/Fatigue_Guide_e-Mar18.pdf), and far more than a sailing ship on day trips would meet.
- **The years above are for a bolt that tires as if it were bright,** and rust only thins it. Stage 4x puts that right, and they come out much shorter. Left out still: bolts loose in their holes, which are struck and not pushed.
- **What load a real ship's waves put on one bolt is not here.** That is for the ship physics to say.
- **Not for deciding whether a real ship is fit for sea.**

## Stage 4x: a rusty bolt worked by the waves (`bolt_rusty` in `lib/waves.cap`)

Cracks start in the pits that rust leaves, so a rusty bolt breaks sooner than one that is only thinner. Give a `Working` the depth of the rust (`w.rust=f.rusted()`) and whether the bolt is wet with sea water (`w.salt=true`). Without them it works as in stage 4w.

**The rule** is one made for [old bridges of steel and wrought iron](https://core.ac.uk/download/401581495.pdf), from tests of steel in water, some of it rusted beforehand. Nothing is lost at 10,000 loads, and two fifths of the strength at 10 million. In life that is some 3 times sooner at a million loads, and 7 times at the most. In salt water it is 3 times sooner at the least, as [rules for ships and rigs](https://ww2.eagle.org/content/dam/eagle/rules-and-guides/archives/offshore/115_fatigueassessmentofoffshorestructures/Fatigue_Guide_e-Mar18.pdf) have it.

What rusted steel bears, over bright. None of these was used to set the rule:

| | Loads | Measured | This says |
|---|---|---|---|
| [Plain steel, 10 to 20 years in the open air](https://publica.fraunhofer.de/handle/publica/289724) | not given | 0.60 to 0.70 | 0.61 to 0.68 |
| [Thin steel, 5 years in the open air](https://komunikacie.uniza.sk/pdfs/csl/2006/04/08.pdf) | 10 million | 0.64 | 0.61 |
| [Plain bars out of old concrete](https://www.sciencedirect.com/science/article/abs/pii/S0950061817313144), lightly rusted | 2 million | 0.82 | 0.68 |
| The same, middling | 2 million | 0.72 | 0.68 |
| [Bolted plates, a month of salt baths](https://gruppofrattura.it/pdf/fig/numero43/103) | 2 million | 0.82 | 0.68 |
| [Smooth plate, a year of salt spray](https://elib.dlr.de/215898/1/s40194-025-02043-0.pdf) | 2 million | **0.43** | 0.68 |

The last is a miss, and on the unsafe side: smooth steel eaten by salt for a year lost far more than this says.

**The jarrah joint of stage 4w,** years until it fails: bolt as if bright, then rusty, then rusty and wet with sea water.

| Worst wave | Kept dry: at sea a tenth of the year | a third | always | Under a leaking seam: a tenth | a third | always |
|---|---|---|---|---|---|---|
| 0.2 | over 100, whichever | over 100, whichever | over 100, 51, 48 | 56, 49, 48 | 49, 39, 39 | 43, 26, 26 |
| 0.3 | over 100, over 100, 98 | over 100, 41, 37 | 46, 22, 16 | 46, 38, 37 | 39, 22, 22 | 28, 10, 10 |
| 0.4 | over 100, 48, 41 | 44, 23, 15 | 15, 12, 5 | 39, 26, 25 | 27, 11, 11 | 13, 5, 4 |
| 0.5 | 59, 29, 20 | 19, 14, 7 | 7, 6, 3 | 31, 17, 15 | 15, 7, 6 | 6, 3, 2 |

"Dry" is free of leaks and not bone dry: damp air alone rusts the bolt slowly, for jarrah is sour.

- **ASSUMED: rust a twentieth of a millimetre deep does all the harm,** coming on evenly till then. That thin steel lost 30% in its first 2 years and only 36% in 5, with next to no weight gone, so it comes early; how deep the rust was is not said. Under a leak that depth is reached in 1.3 years, and three times as deep or a third moves the years by one at most. In the dry it takes 24 years, and matters: for a worst wave of 0.4 and a third of the year at sea, 16, 23 or 33 years.
- **ASSUMED:** the harm is the same share for a bolt in timber as for plain bars and plates; it is added to the bright bolt's life of stage 4w, which is the longest it is likely to be.
- **Sea water here only makes the bolt tire sooner.** It would rust it faster too, and slow the rot; both can be given to a `Fastened` (stage 4u), and are not in the table.
- **Left out:** zinc on the bolt, which puts this off, though not for long (stage 4y); one deep pit worse than the rest; bolts loose in their holes.
- **Not for deciding whether a real ship is fit for sea.**

## Stage 4y: a coat of zinc on the bolt (`lib/rust.cap`)

Give a bolt a coat with `f.bolt.zinc=BOLT_ZINC`, and it does not rust until that is gone. `coat` is what is left of it, and `zinc_eats` how fast it goes. A bolt dipped hot has at least [50 thousandths of a millimetre](https://www.gaa.com.au/bolting/). Without a coat everything works as before.

**Zinc does little for a bolt inside sour timber.** In the open air it grows a skin that saves it. In wood it does not, and [American tests](https://research.fs.usda.gov/download/treesearch/46742.pdf) found it going faster than bare steel. By [CSIRO's rule](https://www.fwpa.com.au/wp-content/uploads/2013/04/ManualNo6-EmbeddedCorrosion.pdf) it goes nearly as fast as iron, and in a hardwood it starts in drier wood: 10% moisture, not 15%.

| How long the zinc lasts, years | Slowing, the longest likely | Steady, the shortest |
|---|---|---|
| Jarrah, always wet | 4.9 | 1.3 |
| Spotted gum, always wet | 17 | 2.4 |
| Oregon, always wet | 23 | 2.7 |
| Huon pine, always wet | 33 | 3.3 |
| Jarrah joint in Melbourne, under a leaking seam | 4.9 | 1.3 |
| The same, free of leaks | 10.7 | 2.1 |

**The jarrah joint of stage 4x,** at sea a third of the year, years until it fails:

| Worst wave | Dry: bare | zinc | Under a leaking seam: bare | zinc |
|---|---|---|---|---|
| 0.2 | over 100 | over 100 | 39 | 40 to 41 |
| 0.3 | 41 | 43 to 50 | 22 | 23 to 26 |
| 0.4 | 23 | 24 to 31 | 11 | 12 to 15 |
| 0.5 | 14 | 15 to 18 | 7 | 7 to 10 |

| Held against | Measured | This says |
|---|---|---|
| 25 laboratory tests in wet timber, 120 days, which the rule was fitted to | 7.4 on average | 7.1; 16 within twice |
| 21 in drier timber, the same | 3.8 | 2.5 |

(Thousandths of a millimetre.)

- **It may well say too much.** For iron the same manual's rule said three times too much for nails out of the rain (stage 4s). American pine gave some 4.4 thousandths of a millimetre in a year of damp, if a garbled table is read aright, and this says 9 to 15 for a softwood of ordinary sourness.
- **How it goes on is disputed,** as for iron: hence two figures. The steady one is from tests in treated timber.
- **ASSUMED:** the coat goes evenly, and the iron is safe until the last of it is gone. A scratch or a bare thread is not followed, nor the way zinc near by goes on guarding bare iron.
- **Left out:** sea water, which was not found measured for zinc in timber; what dipping itself does to a bolt's life under repeated loads, [6% of the strength](https://www.sintef.no/en/publications/publication/2195040) in one set of bolted plates; treated timber.
- **Not for deciding whether a real fastening is sound.**

## Stage 4z: wooden pegs, or trenails (`lib/pegs.cap`)

`peg_bears` is what a peg bears where one timber slides on another, and `peg_gives` how many pulls to and fro it stands. A `Pegged` is one peg through a plank into a frame, growing old in the weather as the `Fastened` of stage 4u does, and worked by the waves as in stage 4w. It rots with the wood round it and does not rust.

**What it bears** is a rule from the [University of Wyoming](https://ftet.com/sites/default/files/2018-07/miller_report.pdf), made for one-inch oak pegs. **How many times** is the [European bridge code's](https://www.phd.eng.br/wp-content/uploads/2015/02/en.1995.2.2004.pdf) rule for wood that shears or bends.

| Held against | Measured | This says |
|---|---|---|
| 22 full-size joints, two pegs each, pulled until they began to give | 5,861 pounds on average | 5,516; 14 within a quarter |

The rule comes from the same report, so this is not a wholly separate test. Single joints run from two thirds of what it says to twice.

**A jarrah peg in jarrah** bears new 10.4 kN if 26 mm thick, 15.7 if 32, and 22.1 if 38. The 20 mm iron bolt of stage 4u bears 22.9.

**The same joint, the same waves,** at sea a third of the year, Melbourne. Years until it fails; the bolt rusts, as in stage 4x:

| Worst wave, kN | Dry: 20 mm iron bolt | 26 mm peg | 32 mm | 38 mm | Under a leaking seam: iron bolt | 26 mm peg | 32 mm | 38 mm |
|---|---|---|---|---|---|---|---|---|
| 2.3 | over 100 | over 100 | over 100 | over 100 | 57 | 43 | 52 | 61 |
| 4.6 | over 100 | over 100 | over 100 | over 100 | 39 | 31 | 39 | 44 |
| 6.9 | 41 | 29 | over 100 | over 100 | 22 | 21 | 31 | 38 |
| 9.1 | 23 | 7 | 42 | over 100 | 11 | 7 | 25 | 32 |
| 11.4 | 14 | fails at once | 18 | 70 | 7 | fails at once | 17 | 28 |

**How far that hangs on small waves.** The code says that wood is not tired at all by swings under 0.15 of its strength in shear and 0.2 in bending, and most waves are smaller. For the 32 mm peg, if that limit were half as high, or there were none:

| Worst wave, kN | Dry: iron bolt | peg, as the code | half the limit | none | Leaking: iron bolt | peg, as the code | half | none |
|---|---|---|---|---|---|---|---|---|
| 6.9 | 41 | over 100 | 45 | 20 | 22 | 31 | 29 | 20 |
| 9.1 | 23 | 42 | 28 | 16 | 11 | 25 | 22 | 15 |
| 11.4 | 14 | 18 | 14 | 11 | 7 | 17 | 14 | 11 |

So under a leak in the two heavier seas the 32 mm peg outlasts the 20 mm bolt whichever is right. In the dry it need not.

- **ASSUMED: a peg in a joint tires as plain wood does.** No test of a pegged joint worked more than 912 times was found. It is the weakest link here.
- **ASSUMED:** the rule holds for pegs thicker than an inch, and for jarrah. It asks for a peg denser than the timber; here they are equal. Tests with thicker pegs exist and could not be read.
- **ASSUMED:** the peg gets as wet, and lasts as long, as the worse of the two timbers. A peg cut from poorer wood goes sooner.
- **The two are not of a size.** A thicker iron bolt would do better: this compares sizes each might have been, and is no verdict on iron.
- **Left out:** how a peg swells and grips when wet; wedges in its ends; its poor hold against being pulled straight out, which is why ships had metal bolts as well; worm; the wood lost to the bigger hole.
- **Not for deciding whether a real ship is fit for sea.**

## Stage 4za: bolts of copper and bronze (`lib/bronze.cap`)

Give a `Fastened` of stage 4u the strength `HARD_COPPER` or `SILICON_BRONZE` in place of iron's, call `wastes_only(f,COPPER_SEA)` so that it does not rust, and for copper set `w.softer=COPPER_TIRES` on its `Working`. Iron works as before.

**Strength.** An inch rod of [hard-drawn copper](https://www.nationalbronze.com/pdfs/C11000.pdf) gives at 303 MPa and [silicon bronze, half hard](https://www.makeitfrom.com/material-properties/Half-Hard-H02-C65500-Bronze), at 300; the iron bolt here at 310. So new, all three joints bear much the same. The Royal Navy's hardened copper bolts were [100 to 110 on Vickers' scale](https://core.ac.uk/download/131316732.pdf), which is as hard as that rod.

**Tiring.** Copper tires sooner than iron: as if every swing were 1.4 times as great. Bronze tires no sooner, and might do better than that.

**Wasting.** In [17 years of tests](https://www.fpl.fs.usda.gov/documnts/pdf1980/baker80a.pdf) copper and silicon bronze wasted far less in timber than coated steel. The figures could not be read, so the rate here is a ceiling: that of [the open sea](https://live.copper.org/publications/pub_list/pdf/A7032-seawater-corrosion.pdf), 25 thousandths of a millimetre a year, whenever the wood is wet.

**The same jarrah joint and the same waves as in stage 4z,** at sea a third of the year, years until it fails. All bolts 20 mm:

| Worst wave, kN | Dry: iron | copper | bronze | 32 mm peg | Leaking: iron | copper | bronze | 32 mm peg |
|---|---|---|---|---|---|---|---|---|
| 4.6 | over 100 | over 100 | over 100 | over 100 | 39 | 43 | 52 | 39 |
| 6.9 | 41 | 34 | over 100 | over 100 | 22 | 26 | 41 | 31 |
| 9.1 | 23 | 12 | 41 | 42 | 11 | 11 | 29 | 25 |
| 11.4 | 14 | 5 | 18 | 18 | 7 | 5 | 16 | 17 |

**If sea water reaches the bolt,** all three metals tire three times sooner at the least (stage 4x), and copper's and bronze's lead shrinks:

| Worst wave, kN | Dry: iron | copper | bronze | Leaking: iron | copper | bronze |
|---|---|---|---|---|---|---|
| 4.6 | over 100 | 55 | over 100 | 39 | 33 | 45 |
| 6.9 | 37 | 12 | 43 | 22 | 12 | 29 |
| 9.1 | 15 | 4 | 15 | 11 | 4 | 14 |
| 11.4 | 7 | 2 | 6 | 6 | 2 | 6 |

- **Copper hangs on one figure.** Hard copper is given as bearing 90 MPa swung 100 million times, for sheet, or 117, for rod, from a table that was garbled. The lower is used. By the higher it would be 1.2 and not 1.4, and leaking it would last 47, 34, 18 and 9 years, against 43, 26, 11 and 5.
- **ASSUMED:** a copper or bronze bolt in a joint tires beside an iron one as bars of the metals do, whatever the number of waves; no test of such a joint was found. Silicon bronze half hard is given the share that was read for spring-hard.
- **ASSUMED:** sea water makes copper and bronze tire three times sooner, as it does steel. For two other copper alloys a year in the sea cost [up to three times](https://findscholars.unh.edu/display/publication375475).
- **Iron is flattered in sea water.** That it rusts faster there is not in the table, as in stage 4x.
- **Left out, and it matters: the wood beside the bolt.** In salt-wet timber, joined metals of different kinds, or zinc fitted to guard them, make lye at the bronze or copper, and that [destroys the wood round it](https://waitematawoodys.com/2018/11/20/what-does-electrochemical-deterioration-in-a-wooden-boat-look-like/). No measured rate was found. Stage 4zb reckons it from the current.
- **Left out:** copper touching iron, which saves the copper and eats the iron (stage 4t); how copper bolts, driven and riveted over, hold when pulled along their length; brass, which loses its zinc in the sea.
- **Not for deciding whether a real ship is fit for sea.**

## Stage 4zb: lye, which spoils the wood beside a guarded bolt (`lib/lye.cap`)

Join bronze or copper to iron or zinc in wood wet with salt water, and a current runs. It saves the bronze and makes lye there, which softens the wood. `lye_deep` is how far the wood is spoiled round a bolt, `lye_leaves` what hold that leaves, to be put into a `Fastened` as `f.spoiled`, and `zinc_spoils` how much timber the lye from so much zinc could spoil. Joints not told of it are as before.

**How it is reckoned.** The current fixes how much lye is made, by Faraday's law. [Hardwood takes up](https://pmc.ncbi.nlm.nih.gov/articles/PMC3335421/) some 1.1 moles in a kilogram and [softwood](https://bioresources.cnr.ncsu.edu/resources/the-limits-of-delignification-in-kraft-cooking/) 0.35, and the lye goes in [as a front](https://www.researchgate.net/publication/274895612), as was seen in poplar. Steeped in lye, [few of 13 hardwoods](https://ir.library.oregonstate.edu/downloads/bz60cx71b) kept half their wet strength; a half is used, the most.

**Jarrah spoiled round a 20 mm bolt,** mm:

| Milliamps on each square metre of the bolt | 2 years | 5 | 10 | 20 |
|---|---|---|---|---|
| 1 | 0.8 | 1.9 | 3.5 | 6.2 |
| 2 | 1.5 | 3.5 | 6.2 | 11 |
| 5 | 3.5 | 7.4 | 12 | 20 |
| 20 | 11 | 20 | 32 | 48 |
| 161, what guards [bare bronze in the open sea](https://repository.library.noaa.gov/view/noaa/39130/noaa_39130_DS1.pdf) | 42 | 72 | 105 | 152 |

**The bronze-bolted jarrah joint of stage 4za,** leaking sea water, at sea a third of the year, years until it fails. In brackets, if spoiled wood keeps a tenth of its hold and not a half:

| Worst wave, kN | No current | 1 milliamp a square metre | 5 | 20 |
|---|---|---|---|---|
| 4.6 | 45 | 33 (25) | 26 (7) | 25 (2) |
| 6.9 | 29 | 20 (16) | 11 (7) | 8 (2) |
| 9.1 | 14 | 11 (9) | 7 (5) | 4 (2) |
| 11.4 | 6 | 6 (5) | 4 (4) | 3 (2) |

- **The current is the great unknown, and everything hangs on it.** None was found measured on a bolt in a ship's timber. Nor was any depth of spoiled wood found with its current, so **the reckoning has not been held against a real case.**
- What is told fits currents of a milliamp or a few, and no more can be said. A government laboratory held that it probably takes more than 10 years to cost the wood some strength, and a boatbuilder [writes of kauri](https://waitematawoodys.com/2018/11/20/what-does-electrochemical-deterioration-in-a-wooden-boat-look-like/) stained in two years, soft in ten and past mending in twenty.
- **Zinc is a way to reckon it on a real ship.** A kilogram eaten sends out lye enough to spoil at most 28 kg of jarrah, or 87 of softwood. Most of it goes to the outside of the metal, and the sea carries it off; how much stays in the wood is not known.
- **ASSUMED:** all the lye made at the bolt stays, goes evenly round and along it, and is taken up a mole for a mole; the bolt presses on wood to half its own thickness deep. Lye goes on to take up more, which would make the ring thinner.
- **What spoiled wood keeps is a guess either way,** hence the brackets: the tests were of wood steeped in strong lye, and in ships it has been found soft enough to dig out.
- **Iron spoils wood too, by rust.** Oak steeped in iron salts lost [17% of its strength in tension in a month and 35% in a year](https://pub.epsilon.slu.se/11071/1/norbakhsh_s_140319.pdf), as in the *Vasa*. But wood against rusting iron was found to keep its strength in [compression](https://ir.library.oregonstate.edu/downloads/bz60cx71b), which is what holds a bolt pushed sideways, so it is not in the joint. It would make timber split sooner.
- **Second hand:** what wood takes up, the front in poplar and the current for bronze were seen only in search extracts, and the laboratory's paper likewise.
- **Not for deciding whether a real ship is fit for sea, nor whether to fit or take off a zinc.**

## Stage 4zc: bolts and pegs side by side (`lib/mixed.cap`)

A `Mixed` is one plank crossing one frame, held by so many bolts and so many pegs. All slip together, each kind a spring until it bears all that it can, and a bolt that is loose in its hole (`loose`) bears nothing until its play is taken up. `share_out` says who takes what, `sea` wears each out by its own share, and when one kind is gone the other has it all. `peg_spring` is how stiffly a peg holds, by the [timber framers' standard](http://dcstructural.com/pdfs/technical/2007_standard_for_design_of_timber_frame_structures.pdf).

| Held against, none of it used to set the sharing | Measured | This says |
|---|---|---|
| [22 pegged joints](https://ftet.com/sites/default/files/2018-07/miller_report.pdf), how stiff | | 19 within twice; 4% low on average |
| [Nails and a loose bolt together](https://jwoodscience.springeropen.com/counter/pdf/10.1007/s10086-011-1216-8.pdf), three sizes, load at 2 mm of slip over that of the nails alone | 1.01, 1.11, 1.11 | 1: the bolt does nothing yet |
| The same, the most they bear over the sum of each alone | 0.98, 0.96, 0.89 | 1 |

**A jarrah plank on a jarrah frame,** at sea a third of the year, Melbourne. Years until the crossing fails, and in brackets which goes first and when. The iron bolt is 20 mm and rusts; the peg is 32 mm:

| Worst wave, kN | One bolt | One peg | Bolt and peg, the bolt tight | the bolt a third as stiff | the bolt 1 mm loose | Two bolts | Two pegs |
|---|---|---|---|---|---|---|---|
| Dry: 9.1 | 23 | 42 | 76 (bolt 34) | over 100 (bolt 72) | 54 (peg 43) | over 100 | over 100 |
| 13.7 | 8 | 8 | 22 (bolt 14) | 35 (bolt 28) | 17 (peg 12) | 41 | over 100 |
| 18.3 | 3 | fails at once | 6 | 15 | 9 (peg 6) | 23 | 42 |
| Leaking: 9.1 | 11 | 25 | 27 (bolt 19) | 30 | 31 (peg 27) | 39 | 39 |
| 13.7 | 4 | 8 | 14 (bolt 7) | 17 (bolt 15) | 14 (peg 11) | 22 | 31 |
| 18.3 | 2 | fails at once | 4 | 7 | 8 (peg 6) | 11 | 25 |

- **A bolt and a peg do not share fairly.** By the European rule a tight bolt is nearly five times as stiff as the peg, so it takes most of every wave and goes first; the peg then has it all. If the bolt is a millimetre loose it is the other way about.
- **They share best when they are about as stiff as each other.** Tests of bolts found them a third to a quarter as stiff as the rule (stage 4v), which is close to the peg: so the middle column may be the likeliest.
- **For this load two of a kind outlast one of each,** at every wave here. That is no reason to leave out bolts: this is only a push along the plank, and a peg holds poorly when the plank is pulled off the frame, which is a bolt's work (stage 4zd).
- **ASSUMED:** the peg is always tight; a peg's stiffness goes as its thickness; the hole does not grow (stage 4zh lets it). A bolt that works its hole larger would start as the fourth column and end as the fifth.
- **ASSUMED:** the load on the crossing is the same whatever holds it. In a ship a crossing that gives passes its load to its neighbours (stage 4v).
- **Left out:** pulling off the frame; caulking; the plank splitting between fastenings set close, and the wood lost to more holes, which counts against pegs.
- **Not for deciding how to fasten a real ship.**

## Stage 4zd: a plank pulled off its frame (`lib/drawn.cap`)

`springs_off` is the pull at each fastening of a plank that has been bent round a hull and wants to be straight. `peg_draws` is what draws a wooden peg out, by how much it has swollen (`peg_grip`), and `washer_holds` what a clenched bolt bears before its ring sinks into the wood. For a bolt driven tight and not clenched there is `drift_draws` in `lib/fasten.cap`.

**What pulls,** kN, on a green jarrah plank, 200 mm by 50, on frames half a metre apart:

| Bent round | At the end fastening | The next | The third | The fifth |
|---|---|---|---|---|
| 8 m | 6.6 | presses on | 2.2 | 0.2 |
| 12 m | 4.4 | presses on | 1.5 | 0.1 |
| 20 m | 2.6 | presses on | 0.9 | 0.1 |
| 30 m | 1.8 | presses on | 0.6 | none to speak of |

**What holds,** kN, one fastening in that plank:

| | As the tests were | If denser wood grips a peg as it does a bolt, 4 times |
|---|---|---|
| 32 mm peg that has dried and shrunk 1% | 0.4 | 1.8 |
| Swollen 1.5% | 1.1 | 4.4 |
| Swollen 5.5% | 1.6 | 6.6 |
| Swollen 5.5% in a hole a sixth too small | 3.6 | 14 |
| 20 mm bolt driven 150 mm into the frame | 73; 18 if wetting and drying loosens it as it does a nail | |
| 20 mm bolt right through, clenched on a 50 mm ring | 36 | |

**So a bent plank needs bolts at its ends, and a few frames in pegs will do.** That is what was done. A [treatise of about 1620](https://sites.google.com/site/shipwrightsfaq/smf-researchnotes/smf-RN-Fastenings) has the ends of planks commonly bolted with iron for fear of starting, and the rest fastened with trenails. [Lloyd's rules of 1891](http://www.bruzelius.info/Nautica/Shipbuilding/Fastening/Lloyds(1891).html) want two bolts in every butt, one right through and clenched. Nothing here was set by either.

- **The pegs are from one small set of tests:** [54 pegs of 6 mm](https://unbscholar.dspace.lib.unb.ca/server/api/core/bitstreams/f02c8a1e-6ff8-4cef-a3d1-086a117bd9d4/content), maple in spruce and the like, six of each kind, not glued. The three kinds in holes that fitted set the rule, so the rule has not been held against others.
- **ASSUMED:** a thick peg swollen as much grips as hard as a thin one. **Not known:** how much harder it grips in dense wood; the two columns are the least and a guess at the most.
- **Wedged pegs are left out,** and ships' pegs were wedged. A wedge holds by its shape and not by swelling, and no test of one was found. It holds much better than this: stage 4ze has an estimate.
- **The spring is a fresh plank's.** Steaming takes much of it out, and so do years: half as stiff a plank pulls half as hard. A plank 50 mm thick pulls eight times as hard as one of 25.
- **ASSUMED,** from memory of the European code: a ring sinks in at three times the strength of wood crushed across the grain, and that strength for jarrah is itself a guess.
- **Left out:** the working of the sea to and fro on a pull; caulking, which drives planks apart; cupping as a plank dries; the bolt rusting (stage 4s); rot.
- **Not for deciding how to fasten a real ship.**

## Stage 4ze: a wedged peg (`lib/wedged.cap`)

Ships' trenails were split at the end and a wedge driven in, which spreads the end like a dovetail. `wedge_holds` is what draws it out then, by squeezing it small again against the rub of wood on wood. `wedge_shears` is what shears the spread end off instead, and `slot_parts` what parts the peg at the bottom of the split. `wedge_stays` says whether the wedge itself keeps in.

**This is an estimate.** No test of a wedged peg was found. The wood on either side is taken to press back with all that it bears across the grain; friction is the [European bridge code's](https://materconstrucc.revistas.csic.es/index.php/materconstrucc/article/download/1482/1746?inline=1) for planed timber, 0.30 damp and 0.17 dry.

**A 32 mm jarrah peg in a 50 mm plank,** its wedge 4 mm thick at the end, kN:

| Spread over the last | Holds, damp | Holds, dry | Would shear off at | Would part at |
|---|---|---|---|---|
| 25 mm | 4.5 | 3.6 | 15 | 46 |
| 35 mm | 5.9 | 4.5 | 20 | 46 |
| All 50 mm | 7.9 | 6.0 | 29 | 46 |

The same peg not wedged holds 0.4 to 1.6, or up to 4 times that if denser wood grips harder (stage 4zd). The end of that plank, green and bent round 8 m, pulls 6.6, and round 12 m, 4.4.

- **So wedging makes several times the difference,** and matters most when the peg has dried: a shrunk peg has lost nearly all its grip, and a wedged one still has its shape. It brings a peg up to about what the end of a hard-bent plank asks, with nothing to spare, where a bolt has 3 times as much and more.
- **Rough checks, neither of them of a peg.** Dovetails [pulled apart in a laboratory](https://www.tfri.gov.tw/main/science_in.aspx?siteid=&ver=&usid=&mnuid=5188&modid=3&mode=&noframe=&cid=164&cid2=931&nid=3514) held no better or worse for their angle; here three times the angle adds 14%. A hammer's head on its wedged handle [has to bear 1,000 pounds](https://www.sfsa.org/wp-content/uploads/2022/01/CISTechReport2021-PennState_Behrend.pdf), 4.4 kN; with guessed sizes this gives 4.4 to 6.8.
- **ASSUMED:** the wedge is thick enough to bring the wood to all that it bears, along the whole length that is spread. A thin or badly driven wedge would do less. What jarrah bears across the grain is itself a guess.
- **Left out:** wood giving way slowly under a steady squeeze, over years; the working of the sea; rot, which often starts at a trenail's end; the plank splitting from the wedge, which is why wedges were set across its grain.
- **Second hand:** the dovetails and the hammer were seen only in search extracts.
- **Not for deciding how to fasten a real ship.**

## Stage 4zf: held tight, and going slack (`lib/slack.cap`)

A bolt's ring, a wedge and a swollen plank all hold by squeezing timber across its grain, and timber does not go on pressing back. A `Tight` follows one such squeeze day by day as the damp changes; `tighten` draws it up again. `squeeze_left` is the share left at a steady damp, `bolt_follows` how far the bolt's own stretch makes up for it, and `bites_after` how far a slack wedged peg slides before its spread end takes hold again.

**Three causes, kept apart:**

- **Slow giving,** from the Wood Handbook's [chapter on strength](https://www.fpl.fs.usda.gov/documnts/fplgtr/fplgtr190/chapter_05.pdf): 60 to 70% of the stress left after a few months, and as much give again as at first after several years. Faster out of doors, by [Eurocode 5's factors](https://help.masterseries.com/knowledge/article/2149).
- **First drying.** The same chapter has green timber give four to six times as much as at first while it dries under load.
- **Shrinking and crushing.** Timber shrinks away from what holds it. Swelling squeezes it harder only until it crushes, and what is crushed is looser when it dries.

**A 20 mm iron bolt under a 50 mm ring in jarrah,** clenched to 7.2 MPa, or as hard as the wood can bear if that is less. What is left, MPa:

| The timber | A month | A year | Five years | Ten years |
|---|---|---|---|---|
| Stays at 24% moisture | 4.4 | 3.0 | 1.9 | 1.4 |
| Laid green, dries to 16% in a year, stays there | loose | loose, 3.6 mm in 100 | the same | the same |
| The same, drawn up each year | loose | loose, 3.6 mm in 100 | 6.7 | 6.9 |

| A year on, and drier by | Left, MPa | A 32 mm wedged peg slides, before it bites |
|---|---|---|
| Nothing | 2.9 | not at all |
| 1 point | loose | 0.3 mm |
| 2 points | loose | 1.6 mm |
| 3 points | loose | 2.8 mm |

| Damp up and down once a year about 20%, by | Days a year the bolt is slack |
|---|---|
| 2 points | 87 |
| 4 points | 204 |
| 6 points | 253 |
| 8 points | 280 |

- **So drying slackens a bolt far more than time does.** One point of drying undoes a bolt clenched as hard as it can be. An iron bolt is so stiff that it follows the timber by only a hundredth of what the timber gives.
- **Drawing up once the timber has dried is what lasts.** Drawn up while still green, it only goes slack again.
- **A wedged peg goes slack too, but keeps its shape,** and holds again after sliding up to 3 mm.
- **How much rests on guesses.** The tables use the stiffness of stage 4zp and the crushing of stage 4zn. The 400 MPa first ASSUMED here had it take 2 points to free the bolt, not 1, and 52 slack days a year in the 4-point row, not 204.

**Against measurements, none of them used to set it.** All were read in search extracts or summaries, not in the papers themselves:

| What was measured | Measured | Here |
|---|---|---|
| [A bridge deck in Alaska](https://research.fs.usda.gov/download/treesearch/5771.pdf) that stayed wet, 2½ years | under 18% lost | 27% |
| [Decks laid at 20 to 30% moisture](https://www.woodcenter.org/wp-content/uploads/2018/08/ritte95a.pdf), drying, 18 months | up to 80% lost | all of it |
| [Bolted softwood joints indoors](https://jwoodscience.springeropen.com/articles/10.1007/s10086-008-0985-1), a year | 23% left | 53% by slow giving alone |
| The same, drawn up at three and six months | 66% left | 89% by slow giving alone |
| [Light squeezes on Japanese cedar indoors](https://jwoodscience.springeropen.com/articles/10.1186/s10086-019-1802-8) | gone, some within 30 days | gone in 30 days, if the air dries it 3 points |

- **Too pessimistic for both bridges.** The bolted joints lost more than slow giving explains. One loss by drying, set to make the first of them right, puts the second at 59% against 66.
- **ASSUMED:** that timber gives across the grain as it does along it; that "a few months" is three and "several years" five; the bridges' bars, stiffness and shrinkage; the cedar's stiffness, shrinkage and drying; that first drying acts evenly from 30% to 12%, once only.
- **Left out:** timber recovering when let go; heat; the squeeze spreading wider than the ring; the peg itself shrinking (`peg_grip` in stage 4zd has that); rust, rot and working, which have stages of their own.
- **Joined to the waves** in stage 4zg.
- **Not for deciding how to fasten a real ship.**

## Stage 4zg: a clamp that loosens, in a sea (`lib/clamped.cap`)

**Stage 4zs has since worked out the damp layer by layer.** The years here are for timber that damp goes through about four times as fast as jarrah was measured, so they are on the gloomy side for clenching, and make too much of July.

A clenched bolt clamps plank and frame together, and the rub between them takes the first of every wave; only what is over reaches the bolt. A `Clamped` follows that clamp day by day as the timbers grow damp and dry (stage 4zf), and `rubs` is what it takes, in newtons. `Working` and `Mixed` now have a `rubs` of their own to put it in: nought unless told, so nothing from before changes.

**A 20 mm iron bolt in jarrah,** a 50 mm ring, a 50 mm plank on 150 mm of frame, clenched to 7.2 MPa, or as hard as the wood can bear if that is less. Melbourne's weather, at sea a third of the year. The bolt itself bears 22.9 kN when new, and the clamp at first rubs off 3.3. Years until the bolt fails:

| Worst wave, kN | Never clenched | Clenched once, when built at 24% moisture | Once, when built dry, at 14% | Once, two years on | Every year | If the clamp never slackened |
|---|---|---|---|---|---|---|
| Dry: 9.1 | 22 | 22 | 27 | 30 | over 100 | over 100 |
| 13.7 | 8 | 8 | 11 | 12 | 27 | over 100 |
| 18.3 | 3 | 3 | 4 | 4 | 8 | 40 |
| Leaking: 9.1 | 11 | 11 | 16 | 17 | 39 | 42 |
| 13.7 | 4 | 4 | 6 | 6 | 17 | 33 |
| 18.3 | 2 | 2 | 3 | 2 | 4 | 22 |

- **A bolt clenched into damp timber gains nothing.** The clamp is gone within three weeks, and the bolt lasts no longer than one never clenched.
- **Drawn up every midsummer it lasts two to four times as long.** The rub in dry timber is then about 1.9 kN at the end of summer and 3.3 at the end of winter. A small part of each wave counts for much, because steel tires as the fourth power of its load.
- **One drawing up, once the timbers have dried, adds only a year or a few.** It has to be kept up.
- **When it is done decides whether it helps.** In July, when the timbers are swollen, it is lost by summer: 31 years and not over 100 in the first row, and elsewhere no better, or barely, than clenching it once.
- **How much rests on guesses.** With the friction halved, as if worn, a bolt drawn up yearly in dry timber lasts 63, 18 and 5 years. **Most rests on how stiff jarrah is across the grain:** a quarter stiffer than taken here, 22 years in the middle row and not 27; a quarter less stiff, 43. Stage 4zo has the squeeze spreading under the ring, and finds that spring is when a bolt needs seeing to.
- **Drying does not make the bolt loose from side to side.** A hole in timber shrinks with the timber round it. The play that `loose` stands for in stage 4zc must come from the hole's being worn or bored large, or the bolt rusting (stage 4zh).
- **Where it comes from.** The friction is the European bridge code's, as in stage 4ze. That it goes in step with the bolt's pull [was measured](https://www.researchgate.net/publication/225736768_Load-carrying_capacity_of_steel-to-timber_joints_with_a_pretensioned_bolt), steel on timber, at 0.37 of the pull; seen in a search extract.
- **Never compared with a real bolted timber joint worked to breaking,** clamped and not: none was found.
- **ASSUMED:** the rub does not wear off, however often the joint slides; each timber's damp follows the mean of what its two sides call for, at the pace of a place a quarter of its thickness in; the clamp adds nothing to what the joint bears once.
- **Left out:** the ring rusting or sinking in; waves shaking the clamp loose; the frame cracking as it dries round the bolt. A bolt clenched by hammer has to be hammered again; one with a nut can be turned.
- **More exact, too:** the share of the rarest waves was being rounded in `Working`, `Pegged` and `Mixed`. One year's sum was out by 3,900 parts in a million and is now out by 2. No year in these tables changed.
- **Not for deciding how to fasten a real ship.**

## Stage 4zh: a bolt loose in its hole (`lib/play.cap`)

A `Play` says how far a plank slides each way before its bolt takes hold, for the `loose` of a `Mixed` or the slack of a `Row`. Three things add up: a hole bored larger than the bolt, wood crushed by the greatest wave so far (`hole_sets`), and rust eaten off the bolt and washed out.

**The wood settles; it does not go on wearing, as far as tests show.** A 12 mm dowel loaded to 0.4 of what it bears [leaves its hole about 0.2 mm longer](https://www.repository.cam.ac.uk/bitstreams/9d0980e6-156c-4102-8292-088529c6b044/download), and joints worked at such loads [were steady within 1,000 times](https://www.researchgate.net/publication/260395316_Stiffness_of_dowel-type_timber_connections_under_pre-yield_oscillating_loads). So a hole opens to suit the greatest wave it has met, and only a greater one opens it more.

**One 20 mm iron bolt and one 32 mm peg in a jarrah plank,** Melbourne, at sea a third of the year. Years until all has failed, and in brackets which goes first and when:

| Worst wave, kN | The bolt always tight | The wood crushed | And all the rust washed out | In a hole bored 1 mm large as well | As the third, but clenched every year |
|---|---|---|---|---|---|
| Dry: 9.1 | 74 (bolt 33) | 60 (peg 49) | 57 (peg 47) | 52 (peg 42) | over 100 |
| 13.7 | 21 (bolt 14) | 18 (peg 13) | 18 (peg 13) | 15 (peg 9) | 91 (peg 73) |
| 18.3 | 6 | 7 (peg 5) | 7 (peg 5) | 5 (peg 3) | 24 (peg 18) |
| Leaking: 9.1 | 27 (bolt 18) | 32 (peg 29) | 29 (peg 25) | 29 (peg 24) | 42 (peg 32) |
| 13.7 | 13 (bolt 6) | 15 (peg 13) | 13 (peg 10) | 11 (peg 8) | 32 (peg 23) |
| 18.3 | 3 | 6 (peg 5) | 6 (peg 4) | 4 (peg 3) | 18 (peg 11) |

- **In a leaking joint, rust comes to matter as much as the crushing.** With a worst wave of 13.7 kN the bolt is 0.82 mm loose in its first year, all of it wood crushed; in its tenth, 0.86 mm if dry and 1.57 if leaking, for rust has taken 0.75.
- **As the bolt loosens the peg takes over, and goes first.** In that leaking joint the bolt takes 11.3 kN of the wave in its first year and 5.6 in its tenth.
- **Boring the hole a millimetre large costs years in nearly every row,** and mends nothing.
- **Clenching every year still helps most, though it cannot close the hole.** The rub of stage 4zg takes the first of each wave, so neither bolt nor peg feels it. The last column has it done at midsummer; see stage 4zg for July.
- **How much rests on guesses.** With half as much wood crushed, with half the friction, or with a peg a third as stiff, clenching every year still beats leaving the same joint alone in every row but one, where both last over 100 years. Whether crushing alone is better or worse than a bolt always tight is not settled: it goes either way.
- **Checks, neither used to set it.** By this, a bolt loaded with all that it bears crushes each hole by 4.2% of its thickness; tests [define that load](https://www.fpl.fs.usda.gov/documnts/fplgtr/fplgtr190/chapter_08.pdf) by 5%. [Another test](https://api.repository.cam.ac.uk/server/api/core/bitstreams/f676e821-6379-4ed9-a3f7-787da4522ee8/content) at the same university found 0.13 mm each way where this has 0.2.
- **ASSUMED:** the crushing goes in proportion to the load and to the bolt's thickness, and is the same in jarrah as in softwood; both timbers' holes give alike; holes stay steady for the millions of waves of a ship's life, where the tests stopped at 1,000; all the rust is washed out, or none.
- **Left out:** the peg's own hole crushing, which would send some load back to the bolt; a loose bolt knocking (stage 4zi has it, for a bolt alone); the crushed wood being stiffer when pushed again; wood softened by rot or lye.
- **Second hand:** the tests were seen only in search extracts and summaries.
- The first column differs a little from stage 4zc, which has each year's waves all at once; here they come every 30 days.
- **Not for deciding how to fasten a real ship.**

## Stage 4zi: a loose bolt knocked (`lib/knock.cap`)

Each time a wave turns, a loose plank slides across the play, gathers speed and strikes the bolt. `knocks` is how hard, in newtons, and `sea_knocking` puts the blows into a `Working` along with the waves themselves. It is mechanics alone, with nothing fitted.

**The blow on a 20 mm iron bolt in jarrah,** 0.8 mm loose each way, newtons:

| The wave's own push | 4 kg slides | 40 kg | 400 kg |
|---|---|---|---|
| 300 | 840 | 1,240 | 1,840 |
| 1,000 | 1,260 | 1,870 | 2,800 |
| 3,000 | 1,840 | 2,750 | 4,130 |
| 6,000 | 2,340 | 3,510 | 5,310 |
| 13,713 | 3,130 | 4,720 | 7,220 |

**Years until that bolt fails,** with no peg beside it, Melbourne, at sea a third of the year. It grows loose as stage 4zh has it, its rust washed out, and 40 kg slides:

| Worst wave, kN | No blows | Blows half as hard | Blows in full | Clenched every year: no blows | half as hard | in full |
|---|---|---|---|---|---|---|
| Dry: 4.6 | over 100 | 89 | 32 | over 100 | over 100 | over 100 |
| 9.1 | 22 | 21 | 10 | over 100 | 75 | 26 |
| 13.7 | 8 | 8 | 3 | 27 | 23 | 7 |
| Leaking: 4.6 | 39 | 17 | 7 | 61 | 32 | 21 |
| 9.1 | 11 | 8 | 3 | 39 | 21 | 7 |
| 13.7 | 4 | 3 | 2 | 17 | 10 | 2 |

- **Small waves are the ones that knock.** A great wave's blow is less than its own push, but a slight one's can be several times it, and there are millions of those. So a loose bolt wears out even in a light sea that would never hurt a tight one.
- **Clenching silences the small waves,** for they do not beat the rub, as long as the clamp lasts. It beats leaving the joint alone in every row here but the last, where with blows in full both fail in the second year.
- **Take the full blow as the worst case.** Nothing here softens it: not tar, nor water squeezed from the gap, nor crushed wood, nor the plank's bending; and every wave is taken to turn right over, small ones as slowly as great. With 400 kg sliding the bolts would mostly fail within four years, sooner than seems likely of real ships.
- **How much rests on guesses.** Bolts in tests were a third to a quarter as stiff as the rule used here (stage 4v), and a third as stiff gives nearly the same as blows half as hard. With 4 kg sliding, about the plank between two bolts, a dry bolt in the 9.1 kN row lasts 18 years, and with 400 kg, 3.
- **Small swings tiring the bolt at all is ASSUMED,** as in stage 4w: one dowel in tests was still whole after 7 million light loads. If slight blows do no harm, this is too gloomy.
- **Checked** against the same motion worked step by step in Python, 36 cases: within 3.2%, and mostly within 1%. The steps were worked for 7.2 seconds between crests and the library has 7.17.
- **Never compared with a real joint.** No test of a loose timber joint knocked by slow waves was found.
- **Not for a bolt with a peg beside it:** the peg holds the plank as it crosses. That is one thing in favour of using both.
- **Not for deciding how to fasten a real ship.**

## Stage 4zj: a plank and all its bolts through the years (`lib/strake.cap`)

A `Strake` is one plank with a bolt at each of its frames. Each bolt ages, rusts, loosens, and tires by what it bears itself (stages 4u to 4zh); as one weakens, the pull goes to the others by `Row` (stage 4v). `Row` now has each clamp's rub, and `pulled`, which finds how a given pull is shared.

**A jarrah plank, 200 mm by 50, with eight 20 mm iron bolts** half a metre apart, Melbourne, at sea a third of the year, pulled along its length from one end. The year the first bolt breaks, and the year the plank fails:

| Its bolts | Worst wave 30 kN | 45 kN | 60 kN |
|---|---|---|---|
| All alike, dry | 57, 68 | 24, 27 | 13, 15 |
| All leaking | 26, 32 | 12, 14 | 5, 7 |
| One leaking, in the middle | 40, 47 | 18, 21 | 10, 11 |
| One leaking, nearest the pull | 46, 54 | 21, 24 | 12, 13 |
| One in a hole 2 mm large, nearest the pull | 42, 50 | 19, 22 | 10, 11 |
| One never there, nearest the pull | 42, 50 | 19, 22 | 10, 11 |
| One never there, in the middle | 38, 47 | 17, 21 | 8, 11 |
| All dry, clenched every year | neither in 100 | neither in 100 | 58, 67 |
| All leaking, clenched every year | 61, 66 | 41, 49 | 25, 35 |

- **Yes, one bad bolt shortens the life of the rest,** by a tenth to about three tenths. Its neighbours take up its share, and steel tires as the fourth power of its load.
- **A bolt in a hole 2 mm large is as good as no bolt,** for this pull. It takes hold too late to help.
- **Loosening evens out the load, and then they all go together.** If bolts never loosened, the one nearest the pull would bear most and break first, at 16 years in the 45 kN column. Loosening by its own load, it hands some to the rest, and the first breaks at 24. But then all are nearly worn out: from the first to the whole plank is 3 years, not 13.
- **So a first broken bolt is a late warning.** At least seven tenths of the plank's life has gone by then.
- **Clenching every midsummer at least doubles the plank's life,** wherever 100 years is long enough to tell; for eight clamps rub off a good part of each wave.
- **How much rests on guesses,** in the 45 kN column. With half as much wood crushed the good plank lasts 34 years, and with bolts a third as stiff, as tests found, 48; one bad place still costs about a fifth to a quarter. With half the friction, the plank that is clenched every year still lasts over 100 years dry, its first bolt breaking at 97, and 42 leaking, not 49.
- **Checked** against three unlike bolts worked separately in Python, and one bolt alone in `Working`.
- **Never compared with a real plank or joint worked to breaking.** Tests of [rows of six bolts or more](https://ascelibrary.org/doi/10.1061/JSDEAG.0001946) did find that small faults in the holes shift much of the load; seen in a search extract.
- **ASSUMED:** the pull is all at one end and the frames are held still; pushed, the bolts share as when pulled; a clamp's rub comes on over the first tenth of a millimetre; a bolt gives out at 15 mm of slip; every wave uses the plank as `sea` has them.
- **Left out:** blows (a tight neighbour stops them; once all are loose they would come, and hasten the end); caulking, which carries some of this in a real ship (stage 4zk); the planks above and below; pegs; the plank splitting or parting.
- **Not for deciding whether a real plank is sound, or how long it will last.**

## Stage 4zk: caulking (`lib/caulked.cap`)

Oakum driven into the seams presses the planks apart, and the rub stops them sliding past each other. A `Seam` follows how hard it presses as the planks swell and shrink; `grips` is what it takes of a push along the plank, and `drive` caulks it again. A `Strake` can now be given seams (`caulk`), and a `Row` has them beside each clamp's rub.

**How hard caulking presses is not known.** Everyone says that it stiffens a hull and spares the fastenings, [this among them](https://wessexresins.co.uk/wp-content/uploads/2018/08/Wooden_boat_restoration_and_repair.pdf), but no measurement was found. So the question here is how hard it would have to press to matter.

**The plank of stage 4zj,** eight 20 mm iron bolts, worst wave 45 kN. The year the first bolt breaks, and the year the plank fails; its oakum 20 mm deep:

| | No caulking | Caulked when built damp, never again, to 0.1, 0.2, 0.5 or 1 MPa | Again every 5 years, at midsummer, to 0.1 MPa | 0.2 | 0.5 |
|---|---|---|---|---|---|
| Above water, dry | 24, 27 | 24, 27 | 53, 75 | neither in 100 | neither |
| Above water, leaking | 12, 14 | 12, 14 | 36, 42 | none breaks; fails at 63 | none; 74 |
| Under water | 24, 27 | 21 to 24, 29 to 33 | 62, 99 | neither | neither |

- **A gentle press is enough, if it is kept up.** At 0.1 MPa, the weight of a kilogram on each square centimetre, the first bolt lasts at least twice as long. A hull has a great length of seam: the eight half-metres here grip 10 kN at 0.2 MPa.
- **Caulked once into damp planks it does nothing above water,** and little under it. They shrink from it as they dry, by half a millimetre and more for each point.
- **When it is done matters more than how hard.** Caulked again every 5 years at midsummer, when the planks are at their narrowest, it is gripped harder each winter. Done in July, when they are swollen, it goes slack by summer, and the dry plank's first bolt breaks at 26 to 29 years, hardly better than none.
- **How much rests on guesses,** at 0.1 MPa and midsummer, for the first bolt of the dry plank. If the oakum springs back 0.3 mm and not 1, 81 years; if 3 mm, 42. If the seam grips fully only after 3 mm of slip and not 1, 31, for the bolts are then loaded first. In the leaking plank, 29 to 34.
- **ASSUMED:** the oakum is a spring that gives slowly as wood does; tarred oakum rubs as damp timber does; and above all that the planks on either side stay still. Where they are pulled along with this one the seams do nothing.
- **"Under water"** has the outer face wet and the inner in the air of the hold, so the plank settles at 21 to 22%, a little drier than the 24% it was built at.
- **Checked** against the same squeeze worked separately in Python. Never compared with a real seam.
- **Left out:** oakum rotting or working out; pitch; the seams pushing the planks off their frames, or bursting the fastenings when planks swell (stage 4zl); two lines of caulking.
- **Not for deciding how to caulk a real ship.**

## Stage 4zl: seams too tight (`lib/swollen.cap`)

Planks that swell against each other do harm three ways: round the turn of a hull they push themselves off the frames (`lifts_plank`), they push the keel and the rail apart with only the frames to hold them (`pulls_frame`, `frame_strained`), and they crush their own edges. `swell_most` is the most that a timber can press, and `across_stiff` how stiff those seven timbers are across the grain; the tables use `cross_stiff` of stage 4zp.

**A jarrah hull launched,** its planks, 200 mm by 50, coming to 22% moisture over two months; frames 100 mm by 150, half a metre apart. At the worst in a year:

| Its planks were | The seams press, MPa | Lifts each plank off each frame, on a curve of 2 m, kN | Pulls each frame, kN | Strains it, MPa |
|---|---|---|---|---|
| Fitted edge to edge at 20%, no caulking | 3.7 | 9 | 93 | 31 |
| At 16% | 11 | 28 | 279 | 93 |
| Caulked at 20% to 0.2 MPa | 0.3 | 0.3 | 3 | 1 |
| At 16% | 0.6 | 0.6 | 6 | 2 |
| At 12% | 0.9 | 0.9 | 9 | 3 |
| At 12%, gently, to 0.1 | 0.5 | 0.5 | 5 | 2 |
| At 12%, hard, to 0.5 | 2.2 | 2.2 | 22 | 7 |

What holds: a 32 mm peg is drawn by 0.4 to 1.6 kN, one wedged by about 8, a clenched bolt by 36. Pushed sideways a 20 mm bolt bears 23 and a peg 16. Green jarrah parts in bending at 68 MPa.

- **Planks fitted edge to edge while dry can tear the frames.** At 16% the strain is 93 MPa, where green jarrah parts at 68, and all the fastenings of the last plank are far overborne. That has wood pressing on past where it begins to crush, as in stage 4zn; without that it is 66, about what it bears. [Boat builders say](https://skills.woodenboat.com/article/ten-things-that-can-hurt-your-wooden-boat/) that swelling tears frames apart like a rope.
- **A caulked seam is a cushion.** The oakum gives, so the same swelling presses a twelfth to a nineteenth as hard.
- **But not if it is driven hard into dry planks.** To 0.5 MPa at 12%, the pull on the last plank is all that a bolt bears sideways, and pegs that are not wedged are drawn off the turn of the hull. That author warns against caulking a hull that has dried out, for this reason.
- **So stage 4zk needs a limit:** caulk when the planks are narrow, but gently. At 0.1 MPa it already did much good there, and here it reaches 0.5 when they swell.
- **How much rests on the oakum's spring,** which is not known. If it springs back 0.3 mm and not 1, caulked at 12% to 0.2 MPa it presses 2.6; if 3 mm, 0.4.

**Checked against seven timbers** [measured in 2026](https://pmc.ncbi.nlm.nih.gov/articles/PMC13805932/), read in a summary. Their line on density has a timber as heavy as jarrah pressing 8.1 MPa at the most round the rings; the ceiling that seams had till stage 4zn, what jarrah bears green, was 7.2.

**It also showed that the stages before this had jarrah too soft across the grain.** Those timbers were 560 to 2,250 MPa stiff at 12% moisture, and all but paulownia are lighter than jarrah; the earlier stages ASSUMED 400. Stage 4zm puts that right.

- **ASSUMED:** the frames alone hold keel and rail together, with no help from decks, wales or ceiling, so this is the worst it could be; a joint in a frame is as strong as the frame; the planks wet evenly to 22%. A soaked hull may be wetter, and press harder.
- **Left out:** crushed edges leaking when the planks dry; planks cupping or buckling; oakum squeezed out; frames that are curved, jointed or steamed.
- **Not for deciding how to plank, caulk or launch a real ship.**

## Stage 4zm: how stiff timber is across the grain, put right

**Stage 4zp has since put this right again for heavy timbers:** the gums are far less stiff than this line has them. The figures here are as they were then; the tables of stages 4zf to 4zo are not.

Stages 4zf to 4zk had jarrah 400 MPa stiff across the grain, ASSUMED, at any damp. Measured timbers say otherwise, so their tables, and stage 4zl's, now take it from `across_stiff`, the trend of seven measured timbers on density, along the rays, to go with the shrinkage along the rays that those stages use; and it falls as the timber wets (`damp_softens`, and `softens` on a `Tight`). For jarrah: 2,630 MPa at 12% moisture, 1,780 at 24 and 1,460 soaked.

**Softer when wet:** 1.20 times as stiff at 6% as at 12, and 0.77 at 20, the middle of many tests [gathered in 1982](https://www.dot.state.mn.us/bridge/pdf/insp/USFS-TimberBridgeManual/em7700_8_chapter03.pdf).

**Checked against two sets of tests on beech, neither used to make it:**

| | Along the rays, this over measured | Round the rings |
|---|---|---|
| [Beech, 5 to 30% moisture](https://www.mdpi.com/1999-4907/12/5/610) | 0.72 to 1.29 | 1.26 to 1.67 |
| [Oriental beech, 10 to 21%](https://www.centrumdp.sk/wr/201601/10.pdf) | 0.84 to 1.13 | 1.19 to 1.30 |

Beech at 30% keeps 57% of its stiffness at 11% along the rays, and 53 round the rings; by this it is 54.

**What it changes.** Stiff timber lets go of its squeeze sooner as it dries, so:

- **One point of drying frees a clenched bolt,** not two.
- **Clenching every year makes a bolt last two to three times as long,** where it was 3 times or more; and a plank's bolts do tire in the end, where they did not in 100 years.
- **It has to be done when the timbers are dry.** In July it gains next to nothing. With 400 MPa that hardly showed.
- **Caulking comes out much as it did,** for there the oakum gives, not the wood.

- **ASSUMED:** jarrah, at 820 kg/m3, goes on along the line of timbers of 357 to 707; the fall with damp goes on evenly to 30%. When it crushes is put right in stage 4zn.
- **Read in summaries and search extracts,** not in the papers.
- The pass and fail tests of those stages are as they were, 400 MPa and all: they check the arithmetic. Only the tables are new.
- **Not for deciding anything about a real ship.**

## Stage 4zn: wet timber crushes sooner

What timber bears across the grain before it begins to crush falls as it wets: `damp_crushes`, and `crushes` on a `Tight`. By the same [gathering of tests](https://www.dot.state.mn.us/bridge/pdf/insp/USFS-TimberBridgeManual/em7700_8_chapter03.pdf) as stage 4zm it is 1.30 times at 6% moisture what it is at 12, and 0.70 at 20; carried on, 0.45 soaked. `crush_dry` is where it stands at 12%, by the Wood Handbook's fit to tested hardwoods. For jarrah that is 11.3 MPa, 7.9 at 20% and 5.0 soaked, where these stages had 7.2 at any damp.

**Against tests that were not used to make it:** [beech](https://www.mdpi.com/1999-4907/12/5/610) at 30% moisture bore 36% of what it did at 11 along the rays and 41 round the rings; by this, 43. In between it falls faster than this says: at 20% this has it bear 44% too much. [Oriental beech](https://www.centrumdp.sk/wr/201601/10.pdf), 10 to 21%, is within 10%.

**But wood goes on bearing after it begins to crush.** The seven timbers of stage 4zl, held fast and soaked from dry, pressed 1.0 to 2.9 times what this has them begin to crush at, 1.9 on average (`PRESSES_ON`). So planks swelling edge to edge are given 1.9 times as much before they can press no harder, and a bolt's ring is not, which is the careful side.

**What it changes, with the higher figure for dry jarrah:**

- **Bolts: a little better** (years as worked then, before stage 4zp)**.** Dry timber can be squeezed harder than was thought, and that outweighs its crushing sooner when wet. Clenched every midsummer, a bolt in dry timber lasts 61, 21 and 7 years by the size of the waves, where stage 4zm had 51, 18 and 6, and never clenched, 22, 8 and 3.
- **Planks fitted edge to edge: much worse.** They can tear the frames.
- **Caulking: the same.** Oakum never presses hard enough to crush anything.

- **This is what the bolts' tables hung on most, till stage 4zo.** Clenched yearly, in the middle row, 19 years or 86 as worked then, by whether wood under a ring stops at the lower limit or goes on bearing.
- **ASSUMED:** jarrah lies on the fit, which was made from hardwoods mostly lighter, which three gums since found bear out (stage 4zp); the fall is even to 30%; the seven timbers were as wet at their hardest as if soaked through.
- **PRESSES_ON is set from those seven,** so they do not check it.
- **Read in summaries and search extracts,** not in the papers.
- **Not for deciding anything about a real ship.**

## Stage 4zo: timber under a ring (`lib/washer.cap`)

**Stage 4zs has since worked out the damp layer by layer.** The years here are for timber that damp goes through about four times as fast as jarrah was measured, so they are on the gloomy side for clenching, and make too much of July.

Stage 4zn left the bolts' tables hanging on whether wood under a ring bears more than wood squeezed all over. It does bear more, for the squeeze spreads along the grain on either side; but by the same spreading it is stiffer, and so lets go sooner as it dries. `ring_holds` and `ring_stiffer` are how much of each: under a 50 mm ring, with 100 mm of timber to spread through, 2.24 times and 2.49.

The strength is [van der Put's rule](https://pure.tue.nl/ws/portalfiles/portal/105168231/A_strength_and_stiffness_model_FINAL_Simon_Aicher.pdf), which was held against 449 tests of six hardwoods and came out 1.05 times what was measured, with a wide scatter. The stiffness is ours, from the same spreading.

**Against [washers pressed into cedar](https://www.researchgate.net/publication/351921891), none used to make it.** This over what was measured:

| Square washer | Yields at | Stiffness | With no spreading: yields at | Stiffness |
|---|---|---|---|---|
| 40 mm, 6 thick | 0.96 | 0.68 | 0.61 | 0.42 |
| 60 mm, 6 thick | 0.78 | 0.86 | 0.56 | 0.60 |
| 80 mm, 6 thick | 1.00 | 1.06 | 0.79 | 0.80 |
| 40, 60 and 80 mm, 4.5 thick | 0.91, 0.88, 1.32 | 0.71, 0.93, 1.44 | 0.58, 0.63, 1.03 | 0.44, 0.65, 1.09 |
| 40, 60 and 80 mm, 2.3 thick | 1.21, 2.17, 3.59 | 0.88, 1.46, 2.39 | 0.77, 1.55, 2.81 | 0.54, 1.02, 1.81 |

Thin washers bend, and bear far less than this says.

**A 20 mm iron bolt in jarrah,** as in stage 4zg. Years until it fails; clenched every midsummer unless it says otherwise:

| Worst wave, kN | Plain column, to 7.2 MPa: stage 4zg | Spreading, to 7.2 | As hard as the wood bears | The same, in July | To 7.2, every month | To 7.2, at the ends of October, November and December | A 75 mm ring, as hard as it bears |
|---|---|---|---|---|---|---|---|
| Dry: 9.1 | over 100 | over 100 | over 100 | 40 | over 100 | over 100 | over 100 |
| 13.7 | 27 | 32 | 37 | 15 | over 100 | 67 | over 100 |
| 18.3 | 8 | 10 | 13 | 5 | 28 | 17 | 63 |
| Leaking: 9.1 | 39 | 33 | 40 | 21 | 42 | 39 | 42 |
| 13.7 | 17 | 13 | 25 | 7 | 33 | 21 | 33 |
| 18.3 | 4 | 4 | 6 | 3 | 22 | 7 | 21 |

- **What spreading adds in strength it mostly takes away in stretch.** In the middle row, 32 to 37 years for the plain column's 27.
- **The figures hang on how stiff jarrah is across the grain,** which nobody seems to have measured. In the middle row, as hard as the wood bears: 25 years if it is a quarter stiffer than taken here, 37 as it is, and over 100 if a quarter less stiff. So go by which way of clenching does better, not by the years.
- **Clenching harder does little.** Every winter the timber swells against the ring and crushes to the same limit, however it was clenched. As it dries in spring the bolt loses its squeeze, till in December it is slack for some two weeks, and that is when it tires.
- **Clenching when it goes slack is what helps.** Seen to every month it lasts over 100 years and not 32, in the middle row. A bolt that is clenched only once a year is best done at midsummer.
- **A wider ring helps too,** for it rubs over more wood: over 100 years for 37.
- **ASSUMED:** the ring is stiff, and round as if square; the timber runs half a metre or more along the grain on either side; each of the two rings has half of the timber to spread through; the frame as the plank. In spring and summer the weather is Melbourne's, and out of the sun.
- **How much rests on friction:** with half of it, as if worn, the middle row has 18, 22, 28, 13, 33, 26 and 97.
- **Left out:** that wood goes on bearing half as much again, or so, as the ring sinks further; a ring sinking a little more each year till it is through; repeated clenching wearing out the clench itself.
- **Read in summaries,** not in the papers.
- **Not for deciding how to fasten or keep up a real ship.**

## Stage 4zp: gums, and the general list, across the grain (`lib/crosswise.cap`)

**Jarrah was too stiff across the grain in stages 4zm to 4zo.** The line there came from seven timbers, none heavier than 707 kg/m3, carried on to jarrah's 820. Three eucalypts have now been found that were tested, two of them heavier than jarrah. MPa, along the rays and round the rings:

| | kg/m3 | Measured | The old line | `cross_stiff` |
|---|---|---|---|---|
| [Southern blue gum](https://bioresources.cnr.ncsu.edu/wp-content/uploads/2017/04/BioRes_12_2_3728_Crespo_AVG_Compar-Analy_Elastic-Constants_Measurement_Methods_Eucalyptus_10947.pdf) | 854 | 1,798 and 754 | 2,857 and 1,810 | 2,026 and 1,202 |
| [Spotted gum](https://opus.lib.uts.edu.au/rest/bitstreams/bc3344d6-01e7-4c3e-9f41-1fcbb3fab346/retrieve) | 1,060 | 2,602 and 1,540 | 4,432 and 2,739 | 2,703 and 1,531 |
| Tallowwood, the same paper | 1,090 | 2,372 and 1,535 | 4,691 and 2,890 | 2,806 and 1,579 |

`cross_stiff` is one line through all ten. It puts jarrah at 1,919 MPa along the rays, not 2,630, and 1,148 round the rings, not 1,675.

**Against seven timbers not used to make it** (two beeches, white oak, alder, oak, ash and birch): 0.71 to 1.24 times what was measured along the rays and 0.82 to 1.41 round the rings. The old line was up to 1.44 and 1.68.

**The general list of materials now agrees with the ship's stages:**

- **Dry jarrah bears 11.3 MPa across the grain,** not 8.8. That was a guess from white oak's ratio; this goes by weight, as for the other hardwoods.
- **The heaviest hardwoods go by weight too.** Wandoo has 20.8 MPa and grey ironbark 21.0, dry, where white oak's ratio had wandoo at 11.8, less than lighter spotted gum's 16.0. Three gums bear the rule out within 15%, two of them past the heaviest timber it was made from.
- **30 more timbers have a stiffness across the grain,** 28 of them by weight, and ASSUMED. Spotted gum's and southern blue gum's are measured, as are blue gum's crushing and pulling apart across the grain.
- **Green jarrah keeps 7.2 MPa,** because the ship's physics has that. By weight it would be 6.5.

**What it does to the bolts.** The tables of stages 4zf to 4zl and 4zo have been worked again. Softer wood lets go of its squeeze later as it dries, so clenching does more good: in the middle row of stage 4zo, 37 years and not 23. The order of what helps has not changed. Seams that are caulked come out the same; planks fitted edge to edge at 16% strain the frames to 93 MPa, not 109, still more than green jarrah bears.

- **The years are not to be relied on.** A quarter more or less stiffness makes 25 years or over 100, and the line is up to 18% too stiff for the three gums themselves along the rays, and 60% round the rings. A test on jarrah would settle more than any further working here.
- **The two heavier gums' crushing** may be where they failed, and not where they began to crush: the paper's summary does not say.
- **Larger pieces seem much less stiff.** [Pieces tested whole](https://pure.tue.nl/ws/portalfiles/portal/105168231/A_strength_and_stiffness_model_FINAL_Simon_Aicher.pdf) had 911 MPa for cumaru and 1,082 for azobe, both heavier than jarrah. That would favour the clamp again, and is not used.
- **Read in summaries,** not in the papers. Softwoods are in stage 4zq.
- The checks of the earlier stages pass as they were; none was altered. `across_stiff` is still there for its own seven.
- **Not for deciding anything about a real ship.**

## Stage 4zq: softwoods across the grain (`soft_stiff` in `lib/crosswise.cap`)

Of the list's ten softwoods only Oregon had a stiffness across the grain. Now all have, and every timber that has one dry has one green as well. MPa at 12% moisture, round the rings to along the rays:

| | Dry | From |
|---|---|---|
| Radiata pine | 288 to 515 | [cubes pressed](https://www.academia.edu/67702151/The_Material_Behaviour_of_Radiata_Pine_Under_Compression), 472 and 481 kg/m3 |
| Baltic pine | 904 to 1,686 | [blocks of Scots pine](https://www.researchgate.net/publication/264426371_Determination_of_the_elastic_constants_of_Scots_pine_Pinus_sylvestris_L_wood_by_means_of_compression_tests), the mean of two shapes |
| Oregon | 715 to 972 | the Wood Handbook's ratios to its stiffness along the grain |
| Western red cedar | 502 to 739 | the same |
| Californian redwood | 880 to 900 | the same, but stiffer round the rings |
| Hoop, Huon, maritime and white cypress pine; spruce, pine and fir | 566 to 1,178 | their weight, ASSUMED |

**Weight tells little of a softwood's stiffness across the grain.** `soft_stiff` is a line through [nineteen kinds](https://www.online-pdh.com/file.php/60/Mechanical_Properties_of_Wood.pdf). Kinds of one weight differ by about a quarter along the rays and a third round the rings, the worst by 1.46 and 1.64 times, and one figure for them all would do nearly as well. So a tested figure is used wherever one was found.

**Against others that it was not made from,** this over what was measured:

| | kg/m3 | Along the rays | Round the rings |
|---|---|---|---|
| Radiata pine | 476 | 2.00 | 2.11 |
| Scots pine, cubes | 504 | 0.77 | 0.78 |
| Scots pine, slim blocks | 504 | 0.53 | 0.64 |
| [Spruce](https://www.woodresearch.sk/wr/201103/03.pdf) | 500 | 1.24 | 1.46 |
| Yezo spruce | 390 | 1.15 | 1.20 |
| Scots pine, another | 550 | 0.99 | 1.18 |
| Japanese red pine | 590 | 0.86 | 0.78 |
| Douglas fir | 480 | 0.98 | 0.78 |

- **One timber gives two answers.** The same Scots pine boards came out 1.45 times as stiff along the rays in slim blocks as in cubes. How a block is cut and measured matters as much as its kind.
- **Oregon and white oak were a tenth too low.** The Handbook's ratios go with a stiffness along the grain a tenth above its bending figure, and that tenth had been left out.
- **Green, 0.56 of dry,** by the fall with damp of stage 4zm, ASSUMED for all; soaked beech kept 0.53 to 0.57.
- **The figures still marked as worked with jarrah too stiff** have been worked again, in stages 4zh, 4zk and 4zl. None changes what was said there.
- **Hoop pine is no true pine, and white cypress no true cypress,** and neither has kin among the nineteen: theirs are the weakest guesses here.
- **Read in summaries,** not in the papers.
- **Not for deciding anything about a real mast or ship.**

## Stage 4zr: iron bands on masts and spars (`lib/banded.cap`)

A band holds only while the spar is as fat as when the band went on. A `Banded` follows a round spar through the weather, with the damp worked out ring by ring from its face to its heart (`Spar`), and says how hard the band grips along the spar (`grips`), how slack it is once it lets go (`gap`), and how hard the iron is pulled (`strained`). `hot` shrinks a band on, `drives` draws it up.

**A band 60 mm wide and 8 thick,** made to fit, put on 300 degrees hotter than the spar, and left or drawn up again to 3 MPa. Melbourne; painted or oiled unless it says bare. In years six to ten:

| | Grip, kN, at the end of February | Of August | The least | Slack days a year |
|---|---|---|---|---|
| **Redwood mast, 300 mm,** fitted at 20% moisture, left | 0 | 0 | 0 | all; slack from day 44 |
| Fitted seasoned, at 14%, left | 0 | 20.0 | 0 | 59, but none for five years |
| Drawn up each midsummer | 27.4 | 55.7 | 26.8 | none |
| Each July | 15.1 | 41.6 | 14.7 | none |
| Every month | 29.6 | 57.7 | 26.9 | none |
| Bare to the rain, left | 2.9 | 19.1 | 0 | 52 |
| **Oregon spar, 150 mm,** fitted at 20%, left | 0 | 0 | 0 | all; slack from day 9 |
| Fitted seasoned, at 14%, left | 0 | 14.5 | 0 | 197; first slack in its first November |
| Drawn up each midsummer | 16.1 | 25.9 | 1.0 | none |
| Each July | 0 | 15.5 | 0 | 188 |
| Every month | 16.4 | 25.9 | 8.3 | none |
| Bare to the rain, left | 0 | 7.7 | 0 | 221 |
| Bare, drawn up each midsummer | 17.3 | 15.1 | 0 | 50 |

- **A band on a spar that is not dry is soon loose,** whatever was done to fit it: in nine days on the thin spar, six weeks on the mast.
- **Even on a seasoned spar it does not last by itself.** On the thin spar it is slack for half of every year.
- **Drawn up once a year at midsummer it keeps its grip,** as with the hull's bolts; in July it does nothing for the thin spar. An old band made to be drawn up has [two iron wedges driven past each other](https://www.boothbayregister.com/article/what-remains-1813-boxer-and-enterprise-sea-fight/22165), which would let a mast shrink and swell.
- **Thin spars need it more than thick ones.** Damp gets to the middle of 150 mm within the season, and keeps five sixths of the year's rise and fall in its width; 300 mm keeps a third.
- **The iron is never in danger:** 82 MPa at the most.
- **How much rests on guesses.** Shrunk on at 150 degrees and not 300, the mast's band left alone is slack 176 days a year, and the thin spar's 217. With the spar half as stiff, as if full of splits, 89 and 199. With a band 3 mm thick, none and 188, for thin iron stretches after the wood. If damp moved as slowly as in oak, as the hull's stages have it, none and 76. By the Wood Handbook's shrinkage for Oregon, 1.5 times the Australian sheet's, 215, and drawn up at midsummer still 76.

**Damp in a spar:** 2.9 x 10^-10 m2/s, [measured in spruce](https://www.researchgate.net/publication/311440239_Moisture_diffusion_in_wood_-_Experimental_and_numerical_investigations) between 12 and 20%; [bridge engineers use 3.0](https://www.bfh.ch/dam/jcr:efff71e4-f44f-47cf-bee3-2c99907a285c/19-ictb2021-franke.pdf). Sixteen rings come within 0.1 of a point of four hundred, worked separately.

- **It does not explain every bridge.** [One in Switzerland](https://www.bfh.ch/dam/jcr:253a1dc5-d393-41fb-8c16-77cf95ebc010/2017%20M%C3%BCller,%20Franke,%20Schiere,%20Franke%20-%20ICTB%20-%20moisture%20content%20monitoring%20in%20timber%20bridges_paper%20V4.pdf) was seen to vary by about 2.5 points a year 200 mm in, where this would have hardly any. Why is not known.
- **ASSUMED:** the spar is free to split, so its width follows its shrinkage along the rays; a band closes no split (stage 4zv has what splits do); it rubs as steel on timber does; a painted face is as damp as the air calls for, and a bare one soaked on any day with 2 mm of rain; the 3 MPa.
- **Left out:** wood charred by a hot band; spikes and bolts through it; shoulders or cleats that stop it sliding; the spar's own swelling with heat; rust; end grain.
- **Never compared with a real band.** None was found measured.
- **The *Enterprize*'s own bands and spars are not known here:** sizes and timbers are stand-ins.
- **Redwood has its shrinkage on the general list now,** from the Wood Handbook.
- **Read in summaries and search extracts,** not in the papers.
- **Not for deciding whether a real fitting is safe aloft.**

## Stage 4zs: damp through planks and frames, layer by layer (`lib/layers.cap`)

The clamp of stage 4zg took each timber's damp as one figure, which moved as fast as a place a quarter of its thickness in. A `Sliced` works it out in twelve layers from face to face, as stage 4zr does for a round spar, and `by_layers` has a `Clamped` use it. Not unless told, so nothing from before changes.

**One figure was far too quick.** From 24%, with faces kept at 12 and 16%, at oak's speed: a 150 mm frame's mean a year on is 18.4% by layers, and was 14.8. Of a year's rise and fall in the air a 50 mm plank keeps 0.68 in its thickness, not 0.96, and a frame 0.20, not 0.37.

**Jarrah is slower still.** [Five boards dried in Queensland's drying project](https://era.dpi.qld.gov.au/id/eprint/3139/1/PN01.1302_Improved_drying_schedules_2005.pdf) gave 1.9 to 3.3 x 10^-11 m2/s, 2.5 on average (`JARRAH_DAMP`), where these stages had oak's 4.5.

**What it does to the bolt of stage 4zo,** clenched as hard as the wood bears. Years until it fails, clenched each midsummer / each July / every month:

| How fast damp moves, 10^-11 m2/s | Dry, worst wave 13.7 kN | Dry, 18.3 kN | Leaking, 13.7 kN |
|---|---|---|---|
| One figure, as before | 37 / 15 / over 100 | 13 / 5 / over 100 | 25 / 7 / 33 |
| 1.9, the slowest jarrah board | over 100 / over 100 / over 100 | over 100 / 63 / over 100 | 33 / 33 / 33 |
| 2.5, jarrah's average | over 100 / over 100 / over 100 | over 100 / 29 / over 100 | 33 / 33 / 33 |
| 4.5, oak | over 100 / 76 / over 100 | 55 / 8 / over 100 | 33 / 11 / 33 |
| 10, jarrah near its face | 36 / 16 / over 100 | 13 / 5 / over 100 | 22 / 7 / 33 |
| 29, spruce | 21 / 12 / over 100 | 7 / 4 / over 100 | 11 / 6 / 33 |

- **In jarrah, clenching once a year may be enough.** Its middle hardly notices the seasons, so the squeeze is not lost each spring. At jarrah's average the leaking bolt lasts till rust ends it, at 33 years, whenever in the year it is clenched.
- **Midsummer is never worse than July,** and is far better in the heaviest sea or in quicker wood. Clenching every month is best or as good in every row.
- **The tables of the stages before stand for quick wood.** One figure comes out nearly as layers do at 10, which is what the same study needed near the face of a jarrah board. So those tables are kept, as the gloomy case.
- **A bolt clenched into damp timber is still lost,** and for longer: jarrah framed at 24% is still at 17% after a thousand days, and goes on shrinking all that while. Clench it every year at first.
- **ASSUMED:** that seasoned jarrah lets damp through as green jarrah does in a kiln, which may well be warmer than a ship; one speed at any depth, dampness and season; no splits, which let damp in.
- **Checked** against the same layers worked separately, and three hundred: within a quarter of a point of moisture a month after a sudden change.
- **Never compared with a real ship's timbers.** Moisture readings taken at two depths, summer and winter, would settle which row to use.
- **Read in a summary,** not in the report itself.
- **Not for deciding how to look after a real ship.**

## Stage 4zt: whole planks by layers, and cupping (`lib/layers.cap`, `lib/strake.cap`)

**The plank of eight bolts, with its damp worked out layer by layer** (`by_layers` on a `Strake`). The year the first bolt breaks, and the year the plank fails; 0 is neither in 100. Clenched every year, at midsummer or in July:

| How fast damp moves, 10^-11 m2/s | Dry, worst wave 45 kN: midsummer | July | Dry, 60 kN: midsummer | July | Leaking, 45 kN: midsummer | July |
|---|---|---|---|---|---|---|
| One figure, as in stage 4zj | 0, 0 | 35, 40 | 58, 67 | 19, 22 | 41, 49 | 19, 23 |
| 2.5, jarrah as measured | 0, 0 | 0, 0 | 0, 0 | 86, 0 | 0, 73 | 0, 63 |
| 4.5, oak | 0, 0 | 91, 0 | 0, 0 | 36, 39 | 0, 72 | 33, 36 |
| 10, jarrah near its face | 0, 0 | 34, 40 | 58, 67 | 19, 22 | 40, 44 | 19, 23 |

**Never clenched, but caulked** to 0.1 MPa when built and again every 5 years, worst wave 45 kN:

| How fast damp moves | Above water, dry: midsummer | July | Leaking: midsummer | July | Under water: midsummer | July |
|---|---|---|---|---|---|---|
| One figure, as in stage 4zk | 53, 75 | 26, 30 | 36, 42 | 14, 16 | 62, 99 | 28, 35 |
| 2.5 | 45, 62 | 28, 33 | 36, 42 | 18, 22 | 53, 82 | 38, 52 |
| 4.5 | 49, 69 | 27, 31 | 36, 42 | 15, 19 | 58, 93 | 35, 44 |
| 10 | 53, 75 | 26, 30 | 36, 42 | 14, 17 | 67, 0 | 31, 38 |

- **Clenching comes out better in slow timber, as for one bolt in stage 4zs.** In jarrah as measured no bolt breaks in 100 years, clenched at midsummer. The leaking plank then fails all the same, at 73, for its bolts have rusted too thin to bear the wave.
- **Caulking hardly cares how fast damp moves, and midsummer is still the time for it.** A plank is only 50 mm thick, so it follows the seasons either way. Caulked in July it does little good at any speed.
- **One figure is as good as layers at a speed of 10,** within a few years nearly everywhere.

**Cupping.** A plank damper on one face than the other bows away from the damp. `tilts` is how many points apart its faces are, by the best straight line; `cup_rises` how far it bows if nothing holds it; `held_flat` and `face_pulls` the stress in one that is held. A jarrah plank 200 mm by 50, through its sixth year in Melbourne:

| | Points between its faces | Bows, if free | Its drier face is pulled, if it never gave |
|---|---|---|---|
| Above water, bare to the rain outside | 1.6 to 5.4 | 0.4 to 1.5 mm | up to 5.1 MPa |
| Under water, the air of the hold inside | 14 to 18.5 | 3.9 to 5.1 mm | 18 to 29 MPa |

- **Below the waterline a plank always wants to curl its edges inwards,** and its bolts hold it.
- **The last column is a ceiling, and under water far too high.** Jarrah pulled across the grain bears about 6.7 MPa, by its weight. Planks do not all split from inside, so the wood must give over the months; `face_pulls` should be used only for quick changes. Stage 4zu has the giving.
- **Green jarrah put straight into dry air** is pulled past what it bears for half a year by that ceiling. That is why thick jarrah is dried slowly.
- **ASSUMED:** the plank is as stiff all through; nothing holds it when it bows; its width shrinks along the rays, 5% to 12% moisture. Sawn the other way it would bow half as much again.
- **Left out:** the bow that comes from the rings' own curve as a board first dries; creep; splits once made.
- **Never compared with a measured bow.** Three studies of cupping boards were found, but none gave its figures in the text that could be read.
- **Not for deciding anything about a real ship.**

## Stage 4zu: planks that split as they dry (`lib/drying.cap`)

The face of a drying plank wants to shrink before its middle does, and is pulled until it splits. Stage 4zt could say only how hard it would be pulled if wood never gave, which came to several times what it bears. A `Drying` lets it give: timber that is loaded while its moisture changes stretches for good, [measured in a eucalypt](https://bioresources.cnr.ncsu.edu/wp-content/uploads/2016/08/BioRes_11_4_8277_Perez_SSA_Perpendicular_Mechanosorptive_Strains_Desorption_Eucalyptus_Boards_9480.pdf), shining gum, three times as much round the rings as along the rays. A layer splits once it has been stretched 2% beyond what its own damp accounts for, the rule of [Queensland's drying project](https://era.dpi.qld.gov.au/id/eprint/3139/1/PN01.1302_Improved_drying_schedules_2005.pdf).

**Green jarrah, 50 mm thick,** by how damp the air keeps its faces:

| Faces kept at | Backsawn: most its face is pulled, MPa | Splits, mm deep, on day | Quarter sawn: most pulled | Splits, on day |
|---|---|---|---|---|
| 24% | 4.4 | no | 6.3 | no |
| 22% | 5.0 | no, but only just | 7.6 | no |
| 20% | 5.4 | 4, day 6 | 8.8 | no |
| 18% | 5.2 | 4, day 4 | 9.7 | no, but only just |
| 16% | 4.7 | 8, day 3 | 10.4 | 4, day 7 |
| 14% | 5.1 | 8, day 3 | 10.3 | 4, day 5 |
| 12% | 3.8 | 8, day 2 | 9.9 | 4, day 4 |

**A seasoned jarrah plank in the hull,** made at 18%, ten years in Melbourne. Splits, mm deep:

| | Backsawn: outside, inside | Quarter sawn |
|---|---|---|
| Above water, painted, or bare to the rain | none | none |
| Under water, the inside in the open air | none, 12 | none, 4 |
| The same, hauled out in hot dry weather for two months every five years, its outside at 9% | 8, 12 | 4, 8 |

- **It splits in the first week or not at all.** After some weeks the face has stretched for good, and is pressed by the wood behind it: from then on it is the middle that is pulled apart, for a year and more.
- **Backsawn boards split first,** though they are pulled less, for they shrink more. [Western Australian drying trials](https://library.dbca.wa.gov.au/static/Journals/080064/080064-20.pdf) name backsawn faces too.
- **Damp air at the start is what saves them:** 22% for backsawn jarrah and 18 for quarter sawn.
- **Hauling out for long in hot weather splits a planked bottom from outside.** Keep it wet or shaded.
- **A dried plank stays wider than small pieces would,** by 0.7% of its width, because its face was stretched.

**Checks.** The same layers were worked separately in Python, day by day. For a drying eucalypt 25 mm thick [others' own working](https://bioresources.cnr.ncsu.edu/resources/simulation-of-drying-stresses-in-eucalyptus-nitens-wood/) had its face pulled by 6.5 MPa at first and then pressed by 9, and its middle pressed by 4.5 and then pulled by 3.5; this method, with jarrah's stiffness and shrinkage and a guessed speed, no splitting allowed, has 6.5, 14, 6 and 4.5. So the start agrees and the end is too strong.

- **ASSUMED:** jarrah gives as shining gum sapwood did, wetting or drying; the 2% for both ways of sawing; that the paper's moisture is a share and not a per cent, which it does not say; a face as dry as the air calls for from the first day, which is hard on thin boards; the plank held flat.
- **Whether it splits is a near thing in most rows,** so take the order of them and not the days. Depths go by twelfths of the thickness, and may be too small, for what a split does to the wood ahead of it is left out.
- **The inside of a real hull is damper than the open air,** so the inside splits under water are likely to be too many.
- **Left out:** how many splits and how long; end splits, which are usually worst; collapse; heat; round spars.
- **Never compared with measured splits.**
- **Read in summaries and search extracts,** not in the papers.
- **Not for deciding how to season timber for, or haul out, a real ship.**

## Stage 4zv: spars that split, and their bands (`lib/rent.cap`)

Every ring of a trunk is tied to its own radius, and timber shrinks more round its rings than along its rays. So a round spar must stretch or split however slowly it is dried, where a plank need not. `rent_deep` says how far in, `rent_opens` how wide, and `rent_stiff` how much softer that leaves the spar under an iron band.

**Spars put up green,** the air holding their faces at 14%. The deepest they have split, as a share of the way to the heart, if the wood parts when stretched 1%; and in brackets if it takes 2%:

| | A week | A month | Three months | A year | After four years, all in one split, it gapes |
|---|---|---|---|---|---|
| Oregon, 150 mm | 0.25 (0.13) | 0.56 (0.19) | to the heart (0.19) | the same | 9 mm |
| Oregon, 300 mm | 0.13 (0.06) | 0.31 (0.13) | 0.50 (0.19) | to the heart (0.19) | 18 mm |
| Redwood, 300 mm | 0.06 (0) | 0.19 (0) | 0.31 (0) | 0.31 (0) | 9 mm, if it split |

- **What the wood bears decides nearly everything, and was not found for softwoods.** The 2% of stage 4zu is a rule for eucalypts. At 1% an Oregon spar splits to the heart within the year, at 2% a fifth of the way.
- **The split follows the drying in,** so a thick spar's goes on deepening for months after it is put up.
- **Redwood splits least,** for its two shrinkages are nearest each other: a point in favour of the redwood masts that these stages assume.

**An iron band on a split Oregon spar,** 150 mm, seasoned; the band of stage 4zr, 60 mm by 8. Slack days a year, in years six to ten, and the least grip, kN:

| Split | Spar's stiffness, MPa | Shrunk on hot, left | Drawn up to 3 MPa each midsummer | Each July | A band shuts the split at, MPa |
|---|---|---|---|---|---|
| Not at all | 1,253 | 197 | 0; 1.0 | 188; 0 | |
| Half way in | 922 | 198 | 0; 7.0 | 88; 0 | 17 |
| Seven eighths | 423 | 199 | 0; 13.3 | 0; 7.6 | 5.3 |
| To the heart | 301 | 200 | 0; 13.3 | 0; 9.9 | 3.6 |

- **A split spar holds a band better, if the band is drawn up,** because the split lets it spring like a clip and follow the band. It does nothing for a band shrunk on once and left.
- **A tight band can shut a deep split:** about 3.6 MPa on one that reaches the heart. Past that the spar is as hard as if whole, which is left out, so the last two rows are not to be trusted much beyond the 3 MPa they were drawn up to.

**Checks.** The softening comes from a disc with one straight split, worked by finite elements in Python on three meshes, the unsplit one agreeing with the exact answer; Oregon's own mesh is met within 1% and 7%. The gaping is plain geometry, and an [article on tropical timbers](https://www.atibt.org/files/upload/technical-publications/publications-bois-tropical/3-SHRINKAGE-DEFORMATION-AND-DRYING-CRACKS.pdf) has a crack of 9 mm for a log dried from 28% to 12; by this it is 8.7, if that log is 120 mm through as its other sums are.

- **ASSUMED:** one split takes it all, and is straight; the wood has not given by the time it parts, though it does (stage 4zu), so splits may be shallower than this; the speed of damp in spruce, for all.
- **Left out:** many small splits, which is how it starts; the split's own strength at its tip; a saw cut made on purpose; what splits do to the spar's strength in bending.
- **Never compared with a measured spar.** Korean tests of saw cuts that opened in drying [round timbers](https://www.woodj.org/archive/view_article?pid=wood-48-3-345) were found, but some opened and some shut, with no rule to them, the drying being hot and quick.
- **Read in summaries and search extracts,** not in the papers.
- **Not for deciding whether a real spar or fitting is safe aloft.**

## Stage 4zw: how strong a split spar is (`lib/rift.cap`)

**Bent, a long spar loses nothing by one straight split, by the sum,** even to its heart, for a split along the grain cuts no fibre. It matters only near the ends and where a spar is held: it leaves less wood at mid depth to bear being sheared, up to half. An Oregon spar would have to reach out less than four times its thickness for that to break it first (`rift_matters`), and no mast, yard or boom is so short. The Forest Products Laboratory (MacLean, 1956) said much the same of round timbers, and New Zealand's Scion of posts and poles; both seen only in search extracts.

**What does matter:**

- **A split right through,** or two that meet. Two halves that slide on each other keep 28% of the stiffness and 49% of the strength (`PARTED_STIFF`, `PARTED_STRONG`), bent the weak way, without bands or friction to help.
- **Twisting.** Split to its heart a spar keeps 56% of its stiffness in twisting, and a torque much less than shears a whole one makes the split run (`rift_twist`, `rift_tears`).
- **A split that winds round.** It follows the grain, so it shows which way the grain runs: and timber whose grain slopes is weaker (`winds_one_in`, `winding_leaves`). This is likely to be worth more to a rigger than anything else here.

**An Oregon spar, split along its length:**

| Split how far to the heart | Keeps of its stiffness in twisting | Torque that tears it further, newton metres: 100 mm thick | 150 mm | 300 mm |
|---|---|---|---|---|
| Not at all (what shears it) | all | 1,500 | 5,200 | 41,000 |
| A quarter | 95% | 1,500 | 4,100 | 23,000 |
| Half | 83% | 1,100 | 3,000 | 17,000 |
| Three quarters | 69% | 890 | 2,500 | 14,000 |
| To the heart | 56% | 780 | 2,100 | 12,000 |

A torque of 2,100 newton metres is 215 kg hung a metre out to one side.

**A split that winds round a 150 mm spar:**

| Goes once round in | The grain slopes 1 in | Bending strength left, on average | By the rule for safe design (which leaves small slopes to its other margins) |
|---|---|---|---|
| 20 m | 42 | 98% | all |
| 10 m | 21 | 94% | all |
| 7 m | 15 | 89% | 74% |
| 5 m | 11 | 82% | 61% |
| 3 m | 6 | 66% | 40% |
| 2 m | 4 | 46% | 40% |

On a thicker spar the same winding is steeper grain: go by the slope, which is the length of one turn over the distance round.

**Checks.** Twisting comes from finite elements worked separately in Python: they give the exact answer for a whole bar within 0.02%, and for one split to its heart the textbooks' figure within 0.1%. The halves are the textbooks' half rounds. The strengths by slope are the Wood Handbook's own rows.

- **ASSUMED:** tearing takes [1,050 joules a square metre](https://rd.springer.com/chapter/10.1007/978-981-10-9017-2_3), measured in spruce; the wood is as stiff in shear one way as the other; one straight split; the Handbook's rows, made for sawn timber, hold for a round spar. They are likely to be too hard on it: [knots and spiral grain are said to weaken round timber little](https://webarchive.library.unt.edu/eot2008/20090115200442/http:/www.fpl.fs.fed.us/documnts/pdf2000/wolfe00d.pdf) when it is left as it grew. A mast is shaved, which cuts its outer fibres, so it lies somewhere between.
- **Tests on old sawn beams differ:** [Douglas fir timbers split at the heart](https://research.fs.usda.gov/treesearch/5746), 140 by 184 mm, were about 15% weaker in bending and no less stiff; and [old railway bridge beams](https://webarchive.library.unt.edu/eot2008/20090115200141/http:/www.fpl.fs.fed.us/documnts/pdf2003/falk03a.pdf) mostly failed in shear, from their splits. This library would give neither. Why the first were weaker is not known here: so do not read "loses nothing" as proved.
- **Left out:** bolts, sheaves and holes, where splits do start and do harm (stage 4zx has what they cut away, not the splits); rot, which a deep split lets in, and which is the greater danger; many splits at once; a load that comes and goes.
- **Never compared with a split spar broken on purpose.**
- **Read in summaries and search extracts,** not in the papers.
- **Not for deciding whether a real spar is safe.** A surveyor or rigger should look at it.

## Stage 4zx: bolt holes and sheave slots (`lib/bored.cap`)

**It matters most which way a hole faces.** A 20 mm bolt hole through the middle of a 150 mm spar takes 22% of its strength in bending if it opens on the stretched and pressed sides, and almost nothing if it lies across at mid depth.

| Bolt hole through a 150 mm spar | Strength left, hole facing the bend | Lying across |
|---|---|---|
| 10 mm | 89% | all |
| 16 mm | 82% | all |
| 20 mm | 78% | all |
| 25 mm | 73% | 99% |
| 38 mm | 60% | 97% |

To be as strong as a whole one of 150 mm, a spar with a 20 mm hole facing the bend must be 162 mm thick.

**A sheave slot, 200 mm long, through a 150 mm spar:**

| Slot wide | Strength left, slot facing the bend | Bent across it, reach 2 m | Bent across it, reach 0.5 m | Section left, pressed endways | What a 16 mm pin bears in Oregon |
|---|---|---|---|---|---|
| 20 mm | 78% | 87% | 63% | 83% | 76 kN |
| 30 mm | 68% | 84% | 58% | 75% | 70 kN |
| 40 mm | 58% | 80% | 53% | 66% | 64 kN |
| 50 mm | 49% | 75% | 47% | 58% | 58 kN |

Bent across the slot, each cheek also bends by itself, more so the longer the slot and the greater the sideways force. The reach is how far off that force acts: near a mast's head it is short, and there the slot costs most of what it does, though the bending there is small.

**The rule is the wood that is left,** with nothing more taken off for the crowding of stress at the hole's edge. [Tests on beams of glued veneer](https://www.apawood.org/Data/Sites/1/documents/technicalresearch/MAT-012-04_Effect-of-Holes-on-the-Structural-Capacities-of-LVL_FullPaper.pdf), 302 mm deep, bear that out:

| Hole through the side | They kept, on average | This gives |
|---|---|---|
| A third of the depth, in the middle | 95% | 96% |
| Two thirds, in the middle | 69% | 70% |
| A third, near the stretched edge | 71% (weakest 68%) | 64% |

- **Tests on whole poles were kinder.** [Holes of 16 to 22 mm in poles of about 250 mm](https://fpj.kglmeridian.com/view/journals/fpro/64/7-8/article-p300.xml) made no difference that could be told from the scatter, 12 to 21%; this would take off up to about 10 to 14%. So it may be a little harsh on round spars.
- **ASSUMED:** solid round wood goes by the same rule as veneer beams; the cheeks of a slot are posts fixed at both its ends that share the force alike; nothing helps that fills the hole. How near the edge the tested holes were was not in what was read: 44.5 mm gives the paper's own sums, and is used.
- **Left out:** splits that start at a bolt or a slot's corner, and bolts pulled along or across the grain near an end; the bending of the pin itself; wear of the cheeks; water and rot in a hole, which on a ship is the usual end of it; holes off the middle in round spars; twisting; shear in very short spars; loads that come and go.
- **Checks.** Holes against sums over a grid of 16 million points worked separately in Python; the slot against the same formula worked separately, not against a finer method or a test.
- **Read in summaries and search extracts,** not in the papers.
- **Not for deciding whether a real spar is safe,** or where to drill one.

## Stage 4zy: a whole spar, and where it breaks first (`lib/pole.cap`)

The last three stages put together: a spar with its taper, what holds it, what pulls on it, its holes, slots, splits, rotten heart and winding grain. It says how much of the strength is used at every place, where it breaks first and why, and how far it bends away.

**What a fault costs depends on where it is.** An unstayed Oregon mast, 12 m long, 200 mm thick at the deck and 100 mm at the head, with the wind spread from 2 to 11 m:

| The mast | Load that breaks it | Of the sound one's | Breaks at |
|---|---|---|---|
| Sound, straight grain | 14.1 kN | all | the deck |
| A 20 mm bolt hole at the deck, facing the bend | 11.8 kN | 84% | the hole |
| The same, lying across | 14.1 kN | all | the deck |
| The same, facing, at 5 m | 14.1 kN | all | the deck |
| A sheave slot, 30 by 200 mm, at 8 or 11 m | 14.1 kN | all | the deck |
| Split to the heart, straight | 14.1 kN | all | the deck |
| Grain winding 1 in 10 | 11.5 kN | 81% | the deck |
| Heart rotten from 7 to 9 m, three quarters of the way out | 14.1 kN | all | the deck |
| The same, nine tenths of the way out | 11.0 kN | 78% | the rot |

These loads are for perfect dry timber broken in a few minutes. A real mast carries much less: go by the shares, not the loads.

**How much each height can spare,** before it and not the deck is the weakest place:

| Height | Thick | Can lose |
|---|---|---|
| 1.5 m, the deck | 200 mm | nothing |
| 3 m | 186 mm | 11% |
| 5 m | 167 mm | 31% |
| 7 m | 148 mm | 56% |
| 8 m | 138 mm | 70% |
| 10 m | 119 mm | 95% |

**This is no comfort about rot aloft.** The table is for one unstayed mast under one spread of wind. A stayed mast is bent and pressed at its hounds and spreaders, not at the deck, and spares much less there. The schooner *Grace Bailey*'s mainmast broke in 2023 [about three quarters of the way up](https://maritime-executive.com/article/uscg-rotten-wood-poor-inspection-caused-historic-maine-schooner-demasting), and a passenger died; the US Coast Guard found rot inside that inspections had missed. Rot also weakens wood before it can be seen, which a heart either sound or gone does not show.

**Checks.** Bending, sideways force, strength used at five places and how far it bends away, against sums over 400,000 slices and a grid across the wood, worked separately in Python: within 0.05%. A rod built in at one end and a beam under its own weight, against the textbook; a cone pulled at its head breaks where it is half as thick again as there, as it should.

- **Left out: that a spar pressed endways bows, and is then bent more by the pressing.** So it is too kind to a slender mast hard pressed by its shrouds. Stage 4zz has it, with the shrouds.
- **Also left out:** stays and shrouds as springs (put in their pulls yourself); twisting; two holes at one place together; blows and tiring; splits that start at holes.
- **ASSUMED:** strength in bending and in crushing are used up side by side; rot and a hole at one place take their shares one after the other; a rotten heart is round, in the middle, and carries nothing.
- **How big:** as many as 40 loads and 12 holes; about 3,300 bytes made once, nothing after. One search of a whole spar looks at over 200 places: it is for looking a spar over, not for every step of a moving ship.
- **Never compared with a spar that broke.**
- **Not for deciding whether a real spar is safe.**

## Stage 4zz: a mast held up by its shrouds and stays (`lib/guyed.cap`)

Stage 4zy's mast, now with up to eight shrouds and stays that pull as springs and can hang slack, a deck, a heel that stands loose or is built in, and the squeeze that all of it puts on the mast. A mast that is squeezed bows, and the squeeze then bends it more: this follows that until it settles, or says that the mast bows out.

**Shrouds move the weak place from the deck to about two thirds of the way up.** The 12 m Oregon mast of stage 4zy, 200 mm at the deck and 100 mm at the head, wind from the side spread from 2 to 11 m; two shrouds, a forestay and two backstays from 10 m, 50 mm2 of steel in each:

*Corrected in stage 4zz2: these tables first took each stay to lie always the same way and the mast to stay as tall as it was, and gave 25.8 kN for the first stayed mast. Both matter, and the figures here have them.*

| Height | Of its strength used when it breaks |
|---|---|
| 1.5 m, the deck | 88% |
| 3 m | 59% |
| 5 m | 15% |
| 7 m | 81% |
| 8.1 m | 100%: it breaks here |
| 9 m | 80% |
| 10 m, the hounds | 21% |

| The mast | Wind force that breaks it | Of the first stayed one's | Breaks at |
|---|---|---|---|
| No stays (its head has gone 3 m by then, past what this can say well) | 14.1 kN | | the deck |
| Shrouds and stays, set up to 3 kN each | 30.4 kN | all | 8.1 m |
| Hung almost slack, 0.1 kN | 31.0 kN | 102% | 8.1 m |
| Set up hard, 10 kN | 28.9 kN | 95% | 8.1 m |
| Pressed down at the hounds as hard as the wind pushes | 23.2 kN | 76% | 8.1 m |
| A 20 mm bolt hole at 8 m, facing the bend | 24.9 kN | 82% | the hole |
| The same at the deck | 29.1 kN | 96% | the hole |
| The same at the hounds | 30.4 kN | all | 8.1 m |
| Heart rotten from 7 to 9 m, half way out | 28.5 kN | 94% | the rot |
| The same, three quarters out | 22.0 kN | 72% | the rot |
| The same, nine tenths out | 12.6 kN | 41% | the rot |
| Grain winding 1 in 10 | 26.2 kN | 86% | 8.1 m |

**Rot aloft that cost the bare mast nothing costs the stayed one a quarter, or more than half.** The forces are for perfect dry timber broken in a few minutes: go by the shares.

**Checks,** against finite elements worked separately in Python, with stays that go slack, and exact answers:

- now against a better reference: see stage 4zz2;
- with no stays and nothing pressing it is stage 4zy's spar.

The checks found two mistakes while this was written: the squeeze was dropped when the strength used was added up, and a hole at one height was missed for the rounding of that height. Both are mended, and tested.

- **ASSUMED:** the stays' stiffness, 5,000 kN for 50 mm2 of steel at 100,000 MPa, as wire rope is less stiff than a bar; a sound deck that does not give.
- **Left out:** spreaders, tops, crosstrees and a topmast; give in the deck, step and chainplates; twisting; gusts and the ship's rolling; whether a stay's fastening breaks first (`pulls` gives its pull).
- **Small bends only:** a mast gone further than a tenth of its height is past what this can say.
- **Never compared with a real mast.** This is not *Enterprize*'s mast: her sizes are not known here.
- **How long it takes:** see stage 4zz2.
- **Not for deciding whether a real mast is safe.**

## Stage 4zz2: shrouds of rope, stays that snap, and rain (`lib/guyed.cap`)

**Shrouds may now be of rope** (`rope`), pulling by rope's own curve; any stay may snap before the mast breaks (`bears`); and rain may shrink them (`shrinks`). Every stay is now followed as it lies when the mast has moved, and the mast comes down as it bows and is squeezed, which slackens its stays.

**That last corrects stage 4zz.** It had taken both as too small to matter. They were not: under an ordinary load the forestay's pull was a quarter too great, and the force that breaks the stayed mast is 30.4 kN, not 25.8. Its first check could not show this, for the finite elements it was set against had been given the same mistake.

The mast of stage 4zz, wind from the side, five stays set up to 3 kN each:

| Stays | Wind force that breaks it | The hounds have gone by then | What goes first |
|---|---|---|---|
| Wire, 50 mm2 | 30.4 kN | 0.46 m | the mast, 8.1 m up |
| Hemp, 200 mm round | 30.5 kN | 0.52 m | the mast, 8.1 m up |
| Hemp, 150 mm round | 32.3 kN | 0.78 m | the mast, 8.1 m up |
| Hemp, 100 mm round | about 32 kN | about 2 m, past what this can say well | the mast swings away |
| Hemp, 150 mm, wet and shrunk by one in two hundred | 27.9 kN | 0.45 m | the mast, 8.1 m up |
| Hemp, 150 mm, shrunk by one in a hundred | does not stand even in still air | | the mast bows out |
| Wire, but the weather shroud bears only 15 kN | 11.1 kN | 0.11 m | the shroud |

- **Rope is no weaker a stay, but lets the mast go much further:** under one ordinary load the hounds went 4.6 cm on wire, 19 cm on hemp of 100 mm and 46 cm on manila.
- **Rain can do more harm than wind.** Hemp that shrinks by one in a hundred, made fast and not eased, pulls so hard on this slender mast that it bows out by itself. That is why shrouds and halyards of hemp are eased in the wet. How much tarred hemp truly shrinks was not found: the two figures are chosen to show it, ASSUMED.

**Checks,** against finite elements in Python that see each stay as it lies and let the mast come down, and settle by Newton's rule:

- pulls, bending and how far the mast goes, on wire, hemp, wet hemp and manila, at once and at two and three times the load: within 0.02% for most, 0.07% at the worst;
- at the forces above that break the mast on wire (set up to 3 and to 10 kN, and pressed down) and on 150 mm hemp, the reference has 1.0004, 1.0009, 1.0002 and 1.0011 of its strength used;
- the mast that does not stand in still air is unsteady there too;
- on 100 mm hemp the reference breaks at 32.6 kN and this stops at 31.4, where the mast begins to swing away: so "about 32".

Tests of stage 4zz whose figures came of its mistake have been given the better reference's; none has been loosened, and the one of the strength used at nearly four times the load has given way to three of the load that breaks the mast.

- **ASSUMED:** hemp as `HEMP_MOST` and `HEMP_BEND` of `rigging.cap` have it, from thin plaited rope that pulled evenly; laid rope, new, gives more at first. Rope that has been worked, and creep, which slackens it for weeks, are left out.
- **How long it takes:** thousandths of a second to settle one load, and up to about half a second to find what a mast stands. For looking a mast over, not for every step of a moving ship.
- **Never compared with a real mast,** and not *Enterprize*'s.
- **Not for deciding whether a real mast is safe.**

## Stage 4zz3: a topmast (`topmast` in `lib/guyed.cap`)

A second spar whose heel stands on the first at the trestletrees, and which the cap holds to the first one's head. Each has its own timber, taper, holes and rot; stays may go to either.

**Where they stand side by side they share the bending in a cross:** the topmast is bent most at the cap and not at all at its heel; the first spar not at all at its head, and most at the trestletrees. So the topmast's weak place is at the cap.

**The example is a schooner's mast of the height of *Enterprize*'s, not hers.** Hers stand [17.7 m from deck to masthead](https://southernwoodenboatsailing.com/news/a-reinactment-25-years-on), of Californian redwood, with spars of Oregon and [tarred hemp rigging](https://en.wikipedia.org/wiki/Enterprize_(replica)); her beam is 5.4 m. **All else is ASSUMED:** 300 mm thick at the deck and 240 at the cap; a topmast 8.2 m long, 180 mm at the cap and 100 at the truck, with 1.5 m of it beside the first; one shroud each side of hemp 150 mm round, one topmast backstay each side of 80 mm, and stays forward.

With 9 kN of wind from the side on the mast and 3 on the topmast:

| | Of its strength used, at the most | Where, above the deck | The truck has gone |
|---|---|---|---|
| All sound, all standing | 17% | topmast, at the cap, 11 m | 0.94 m |
| No stays at all | 51% | the deck | 2.9 m |
| Topmast stays and backstays gone, or hung slack | 21% | topmast, at the cap | 1.2 m |
| Topmast rotten three quarters out, 0.5 m each side of the cap | 25% | the rot | 0.94 m |
| First mast's head rotten three quarters out, trestletrees to cap | 20% | the rot, at the trestletrees | 0.94 m |
| First mast rotten three quarters out at the deck | 25% | the rot | 0.94 m |
| A 20 mm bolt hole through the topmast at the cap, facing | 20% | the hole | 0.94 m |
| A fid hole 60 mm wide, 0.3 m above the topmast's heel | 17% | topmast, at the cap | 0.94 m |
| Hemp shrunk by one in two hundred | 18% | the topmast stay | 0.70 m |
| By one in a hundred | 27% | the topmast stay | 0.84 m |
| By one in fifty | does not stand in it | | |

- **The fid hole costs nothing** for bending, being where the topmast is bent least. It still bears the topmast's weight and its rigging's pull: `sheave_bears` of `bored.cap` has what a pin through a spar bears.
- **These shares are for perfect dry timber,** a steady wind and a few minutes. Real timber, gusts and the ship's rolling leave far less to spare. The shares against each other are what the table is for.
- **What it would take to break it is not in the table:** 9.7 times the load the tests use, by when the mast would have gone 5 m, far past what small bends can say.

**Checks,** against finite elements worked separately in Python: two spars tied at two places, each stay seen as it lies, settled by Newton's rule. Bending, pulls and how far it goes, with no stays, and on six of hemp at once and three times the load: within 0.02% for nearly all, 0.1% at the worst. The load that breaks it, and where: 0.01%. With one spar all is as it was, and those checks pass unchanged.

- **ASSUMED:** the trestletrees, cap and fid do not give; the topmast stands right over the first and not a hand ahead, which would bend both a little.
- **Left out:** futtock shrouds and crosstrees, which spread the topmast's rigging; topmast shrouds made fast at the top and not on deck; a gaff or yard that pushes on the mast where it lies; many shrouds a side, counted here as one.
- **Not for deciding whether a real mast is safe.**

## Stage 4zz4: a mast in a ship that rolls, and in gusts (`lib/tossed.cap`)

When a ship rolls, the weight of her masts and yards hangs to one side, and at the end of each roll it is thrown outward besides. This lays that on stage 4zz3's mast, with the wind; says how long the mast takes to sway by itself; how much more a gust does than a steady wind (`gusty`); and how many rolls the wood stands before it tires.

The schooner's mast of stage 4zz3, **its thicknesses and rigging ASSUMED,** with 150 kg of yard and sail at the trestletrees (ASSUMED), 0.6 m of it below the line she rolls about (ASSUMED: the waterline), in 12 kN of wind from the side:

| | Of its strength used, at the most | Where | The weather shroud pulls |
|---|---|---|---|
| Upright and still | 17% | the deck | 20 kN |
| Lying over 15 degrees | 18% | the deck | 21 kN |
| And rolling 10 each way in 5 s | 20% | the deck | 24 kN |
| 20 each way in 5 s | 21% | the deck | 26 kN |
| 20 each way in 4 s | 24% | the deck | 30 kN |
| 20 each way in 3 s | 29% | the deck | 38 kN |
| 20 in 4 s, with 300 kg more at the trestletrees | 32% | the deck | 42 kN |
| 20 in 4 s, mast rotten three quarters out at the deck | 36% | the rot | 30 kN |
| 20 in 4 s, topmast rotten three quarters out at the cap | 25% | the rot | 30 kN |
| 20 in 4 s, hemp shrunk by one in a hundred | 28% | the topmast stay | 41 kN |
| No wind: 20 each way in 4 s | 8% | 9.5 m | 12 kN |
| No wind: 30 each way in 4 s | 13% | the deck | 18 kN |
| A gust of 1.4 times the speed in 2 s, lying over 25 | 35% | topmast, at the cap | 41 kN |
| The same gust as she rolls 10 each way in 5 s | 37% | the deck | 41 kN |

- **A gust does more than rolling.** Wind half as fast again pushes twice as hard and more; a roll of 10 to 20 degrees in 4 to 5 seconds adds a tenth to a third.
- **Weight aloft tells when she rolls,** and tightens the weather shroud more than it strains the mast.
- **The mast sways by itself in about 0.76 s,** far quicker than any roll, so it follows the roll and hardly shakes: that adds 2 to 7% to the roll's part.
- **Rolling tires sound wood slowly:** by the rule most of these never would. With the greater weight aloft it would be some 16 million such rolls, two years of nothing else; at 20 degrees in 3 seconds 40 million, near four years; rotten at the deck, 13 million, a year and a half. No ship rolls so all the while, but the rule was made from small sound pieces and few so long, so these are no more than a rough guide.

**Checks,** against finite elements worked separately in Python:

- still, leaning, and swung outward: within 0.1% for nearly all, 0.2% at the worst;
- the time to sway, against the exact answer for the shape: 0.5% too long upright, 0.9 at 10 degrees, and 3.7 at 20, where a stay comes and goes;
- rolls followed moment by moment through three of them, against this library's two ends: the most used was 1.6% less than it was in one, 0.7% less in another, and 0.3% more in no wind.

- **ASSUMED:** she rolls as a pendulum swings, evenly, about a line that stays; the wood tires by the bridge code's rule for bending; the wind blows as hard at each end of the roll, but for her lean.
- **Left out:** her heaving and being thrown sideways, which can add as much again; pitching, which works the mast fore and aft; sails that fill and flog as the mast swings; the shock of a slack shroud that comes taut; rot and damp, which tire wood sooner.
- **Not for deciding whether a real mast is safe.**

## Stage 4zz5: the jerk of a slack shroud (`lib/snatch.cap`)

Stage 4zz4 had only the two ends of a roll. This follows the mast from moment to moment, as the ship rolls and the wind gusts, so a shroud that hangs slack and comes taut stops a mast that is already moving, and pulls harder for it.

**It is made for a moving ship.** What the mast does under 41 sideways pulls is worked out once, some tenths of a second's work; after that a step costs between one and two millionths of a second, and allocates nothing. The wind may change at every step.

The schooner's mast of stage 4zz4 (**thicknesses, rigging and yard weight ASSUMED**), rolling 20 degrees each way in 4 seconds. Its lower shrouds are of hemp 150 mm round, 9.9 m long, so one in a hundred is 10 cm:

| Shrouds and stays let out by | No wind: strength used | If it went gently | A lower shroud's greatest pull | If it went gently | 12 kN of wind: strength used | The weather shroud |
|---|---|---|---|---|---|---|
| Nothing: set up to 3 kN, the topmast's to 1 | 10% | 9% | 13 kN | 12 kN | 27% | 32 kN |
| 0.14 in a hundred: just slack | 12% | 11% | 13 kN | 11 kN | 28% | 31 kN |
| 0.5 | 19% | 15% | 13 kN | 10 kN | 33% | 30 kN |
| 1 | 33% | 21% | 21 kN | 6 kN | 39% | 27 kN |
| 1.5 | 35% | 26% | 12 kN | 3 kN | 45% | 25 kN |
| 2.5 | 40% | 30% | nothing | nothing | 60% | 21 kN |

- **The jerk is worst rolling in no wind,** when the mast falls from side to side: with 10 cm of slack a shroud pulls more than three times what it would if the mast went gently.
- **With wind to hold it to one side** the mast does not fall about, the weather shroud stays taut, and the jerk adds only a tenth, until the shrouds are let out by more than 1.5 in a hundred: at 2.5 it adds nearly a half.
- **Slack costs the mast more than it costs the shrouds.** The mast bears what they do not: 10 cm more than triples what it uses in no wind.
- **Even so these shrouds are far from breaking,** at some 147 kN as `rigging.cap` has new hemp; old hemp, and what the shrouds are made fast to, may be another matter.

**Checks,** against finite elements followed the same way in Python for two rolls, with every stay seen as it lies at each moment:

| | A shroud's greatest pull | Strength used, at the most |
|---|---|---|
| Let out by 1 in a hundred, no wind | 5% over on one side, 1% over on the other | 17% over |
| By 2, no wind | 4% over | 7% over |
| By 1, in 12 kN of wind | 2% over | 5% over |

So it is a rougher tool than the stages before, and errs towards using too much. Left to hang, it stays where it should; let go, it sways in its own time to 1.1%. These, and the last row of the table above, are as they came out once stage 4zz7 had mended how the mast is followed.

- **ASSUMED:** the mast takes only the shapes that a steady sideways pull would give it; a damping of 0.05 of what would just stop it swaying. [About 0.10 was measured](https://journals.lib.unb.ca/index.php/IJFE/article/view/30144) for a logging spar on wire guys with its cableway, and never twice alike; a ship's mast by itself may have less.
- **Left out:** the shrouds' own weight, which whips when they come taut; the mast's quicker shaking; how rope gives back less than it takes, which stage 4zz6 adds; the ship's heaving and pitching; blocks and lanyards.
- **Not for deciding whether a real mast is safe.**

## Stage 4zz6: hemp that gives slowly, and gives back less than it takes (`lib/eased.cap`, `lib/snatch.cap`)

Two things that stage 4zz5 left out. **Hemp goes on stretching under load for hours and months**, so shrouds let themselves out; `eased.cap` follows one rope through that, and tells `guyed.cap` how much longer it has grown. **And a rope does not give back all the work put into it**; `snatch.cap` can now take that off, if told to (`loses`).

**A new shroud left alone.** Hemp 150 mm round, set up to 3 kN, held fast at both ends:

| Air | After an hour | A day | A week | A month | A year |
|---|---|---|---|---|---|
| 50 per cent damp | 1.5 kN | 1.2 | 1.1 | 1.0 | 0.8 |
| 60 | 1.3 | 1.0 | 0.8 | 0.7 | 0.6 |
| 80 | 1.0 | 0.8 | 0.7 | 0.6 | 0.5 |

**The same shroud at sea for a day**, pulled steadily, and then left:

| Pull all day | Let out on coming in, in a hundred | After a night | After a week in harbour |
|---|---|---|---|
| 5 kN | 0.33 | 0.10 | 0.09 |
| 10 kN | 0.66 | 0.11 | 0.09 |
| 20 kN | 1.33 | 0.17 | 0.09 |
| 30 kN | 1.99 | 0.25 | 0.10 |

- **It is the day's sailing that slackens a shroud, not the setting up.** One in a hundred is 10 cm in a shroud of 9.9 m, which stage 4zz5 found more than triples what the mast uses rolling in no wind.
- **Much of it comes back in the night**, so a shroud that hangs slack on coming in may be taut by morning. How much really does is the least sure thing here: see below.
- **Setting up every morning helps, slowly.** Out 12 hours at 20 kN and in for 12, it is let out by 1.23 in a hundred on the first day, 1.13 on the third, 1.04 on the seventh and 1.01 on the thirtieth. Stretched first for a day at a fifth of its strength, 1.20 on the first.

**The jerk is hardly softened.** The schooner's mast of stage 4zz5, rolling 20 degrees each way in 4 seconds, its hemp keeping none and then 40% of the work:

| Let out by, in a hundred | No wind: strength used | With 40% kept | A lower shroud's greatest pull | With 40% kept | 12 kN of wind: strength used | With 40% kept |
|---|---|---|---|---|---|---|
| 0 | 10% | 11% | 13.4 kN | 13.7 kN | 27% | 26% |
| 0.5 | 19% | 21% | 12.5 | 16.8 | 33% | 31% |
| 1 | 33% | 32% | 21.1 | 19.6 | 39% | 38% |
| 1.5 | 35% | 34% | 11.9 | 11.9 | 45% | 45% |
| 2.5 | 40% | 40% | 0 | 0 | 60% | 58% |

A rope keeps back work only as it is let go, after the jerk; it makes the next swing smaller, not this one. With a little slack it even makes matters worse, by changing how the swing falls in with the ship's roll. Stage 4zz5 said that it would soften the jerk: where it does so at all, it is by some 3 to 7 in a hundred.

**Sources**

- **Giving slowly:** single hemp fibres, by Cisse, Placet and others, 2015, two papers read through a tool and not by eye ([25 fibres](https://publiweb.femto-st.fr/tntnet/entries/9778/documents/author/data), [pull and damp](https://publiweb.femto-st.fr/tntnet/entries/9773/documents/author/data)). In an hour 25 fibres gave 0.91 of what they had given at once, four fifths of that either way from fibre to fibre; one gave 0.41 for each tenfold of time, and four others, pulled harder, 0.52 to 0.75. Damp: three fibres, one at each.
- **Keeping work back:** [manila braids, 2025](https://www.sciencedirect.com/science/article/pii/S2214509525000154), read the same way: about half of the work over ten pulls to a fifth of their strength, and about 40% at the tenth.
- **Riggers do stretch rope first:** the *Endeavour* replica's manila for [24 hours](https://www.sea.museum/aboard-endeavour/rigging-project) before tarring, and [its shrouds still need seizing afresh at the deadeyes](https://stg.cms.seamuseum.net/2011/03/02/rerigging-endeavour-part-1). Neither page says by how much it stretched, so nothing here could be compared with it.

**Checks:** `eased.cap` agrees with the same nine parts followed in finer steps in Python to 0.13%, over an hour to a year, dry and damp, evenly and unevenly stretching, set up four times over. Followed at every sixtieth of a second it agrees with one long step to 0.3%. A mast let go swings to the far side as far as the work left to it allows, to 0.02%. These test the arithmetic, **not the hemp**.

- **ASSUMED:** a rope gives slowly in the same share of its own quick stretch as its fibres do of theirs, and at pulls far lighter than those tested; it goes on by the logarithm of time for years, though the tests lasted hours; laid, tarred hemp keeps back as much work as a braid of manila.
- **Left out: what never comes back.** New rope beds down for good when first stretched; no figure was found. So stretching first and setting up again do more good than this says, and new rope that was not stretched lets itself out by more. Also working to and fro, which made one fibre give faster, and lanyards and seizings that slip.
- **Not for deciding how often a real ship's rigging needs setting up.** Her riggers know; what they have measured would be the best thing to put here.

## Stage 4zz7: a ship that pitches and heaves (`lib/seaway.cap`, `lib/tossed.cap`, `lib/snatch.cap`)

Until now the ship only rolled. Now her bow may go down and up as well, throwing the mast forward and aft, and she may be lifted and dropped, so that everything on her weighs more and less. `tossed.cap` takes all of these at once, for a ship caught at one moment; `snatch.cap` follows the mast from moment to moment, fore and aft as it did from side to side. `seaway.cap` says how far a regular swell from ahead heaves and pitches her.

**Pitching into a swell.** A box as long as *Enterprize* is on deck, [16.1 m](https://www.southernwoodenboatsailing.com/news/a-reinactment-25-years-on), meets waves 1 m high at 3 m/s, about 6 knots, with no wind. The mast is that of the stages before (**thicknesses, rigging and yard weight ASSUMED**); strength used, at the most:

| Waves, crest to crest | Met every | She pitches each way | Rises and falls each way | Shrouds straight out from the mast | Shrouds led 20 degrees aft |
|---|---|---|---|---|---|
| 24 m | 2.6 s | 4.7 degrees | 0.20 m | 13% | 7% |
| 32 m | 3.2 s | 4.3 | 0.32 | 8% | 4% |
| 45 m | 4.0 s | 3.5 | 0.40 | 4% | 3% |
| 60 m | 4.7 s | 2.8 | 0.44 | 3% | 3% |
| 100 m | 6.5 s | 1.8 | 0.48 | 3% | 3% |

**Pitching harder,** once every 3 seconds:

| Each way | Shrouds straight out, set up | The forestay's greatest pull | Shrouds led 20 degrees aft | Straight out, all let out by 1 in a hundred |
|---|---|---|---|---|
| 3 degrees | 6% | 3 kN | 3% | 13% |
| 6 | 13% | 7 kN | 8% | 26% |
| 9 | 21% | 10 kN | 14% | 36% |
| 12 | 28% | 13 kN | 19% | 49% |

- **Short steep waves are the hard ones,** though the ship rises less in them: they come oftener, and it is the quickness that throws the mast.
- **What holds a mast from pitching forward is that its shrouds lead aft.** Straight out they hardly help, and the wood does the work; 20 degrees aft nearly halves it. Once they hang slack by 10 cm in 9.9 m that help is gone: led aft or not, the mast uses the same.
- **Heaving matters little** by itself: half a metre each way in 3 seconds changes what the mast uses by less than a hundredth part.

**A mistake mended on the way.** `snatch.cap` had let the whole mast sway in one shape. Against finite elements that did for rolling, but it put the forestay's pull in pitching a quarter too low, because a mast brought up short by a stay whips in another shape. It now follows the mast through the shapes it takes, each with its own share of the push. Rolling hardly changes, and the tables above have been brought up to date.

**Checks,** against finite elements in Python with the whole rig turned round to suit:

| | This library | Finite elements |
|---|---|---|
| Still, bow down by 10 degrees in 4 kN of wind | 5.3% | 5.3% |
| Still, bow down by 8, leaning 12, thrown both ways and dropping | 9.2%, a shroud 10.96 kN | 9.2%, 10.96 kN |
| Pitching 8 degrees each way in 3 s: the forestay | 12.7 kN | 12.7 kN |
| the strength used | 20% | 18% |
| Let out by 1 in a hundred: the forestay | 8.1 kN | 8.6 kN |
| the strength used | 27.5% | 27.0% |

Still, all agree to 0.3%. Followed, the pulls are within 6% and the strength used is up to 12% too high.

- **ASSUMED:** a swell all alike, from dead ahead, in deep water; the ship a box that floats at each moment as if the water stood still. Her own weight, by which she would pitch further when waves come as often as she would pitch by herself, and much less when they come oftener, is left out: so the first two rows of the first table are the least sure, and may be out either way. The mast is taken to stand over the line she pitches about; `afore` moves it.
- **Left out:** rolling and pitching followed together, which stage 4zz8 does: here each is followed by itself, and adding the two commonly says too much; being thrown ahead and back by the waves; slamming; sails; the masts tied to each other by a stay, as a schooner's may be.
- **No measured motions of a ship this size were found** to set beside it.
- **Not for deciding whether a real mast is safe.**

## Stage 4zz8: rolling and pitching at once, and a shroud that parts (`lib/whipped.cap`)

`snatch.cap` follows the mast one way at a time. This follows it both ways at once: several weights along the mast, joined by its own springiness, with **every rope pulling for itself** from wherever the mast has got to. So one shroud can go slack while another comes taut, a stay can be let out while the ship is under way, and one that is pulled beyond what it bears breaks, and the mast goes on without it.

**Which to use.** `whipped.cap` is nearer the truth and takes about 50 millionths of a second for a sixtieth of a second of sailing, some 0.3% of the time there is; `snatch.cap` takes one millionth. For one ship close at hand, this; for many far off, that.

**Rolling 20 degrees each way in 4 seconds and pitching 6 in 3,** no wind, for 12 seconds. The schooner's mast as before (**thicknesses, rigging and yard weight ASSUMED**); strength used, at the most:

| Shrouds and stays let out by | Rolling only | Pitching only | Both at once |
|---|---|---|---|
| Nothing: set up | 9% | 12% | 14% |
| 0.5 in a hundred | 18% | 22% | 24% |
| 1 | 28% | 26% | 29% |
| 1.5 | 31% | 25% | 39% |

- **Both at once is worse than either, and much less than the two added.** The mast is seldom flung hardest both ways at the same moment.
- **With more slack the two feed each other:** at 1.5 in a hundred, 15 cm in these shrouds, both at once uses a quarter more than rolling does.

**The weather lower shroud parts,** as she lies over 10 degrees, each side having the one lower shroud that this mast is given:

| Wind on mast and sails | Strength used before | At the worst, as it parts | Once she is still | The topmast's weather shroud |
|---|---|---|---|---|
| 4 kN | 6% | 23% | 16% | 2 to 5 kN |
| 8 kN | 12% | 42% | 30% | 3 to 9 kN |
| 12 kN | 18% | 61% | 44% | 5 to 12 kN |

- **It is the going that is hard on the mast:** flung to leeward, it uses some 40% more than it does once it has come to rest.
- **The topmast's shroud is left to hold it,** and pulls two and a half times what it did. A real ship has several shrouds a side for just this.

**Checks,** against finite elements followed the same way in Python, with every mast's part and every stay seen at each moment:

| | Strength used | Pulls in the lower shrouds and the forestay |
|---|---|---|
| Rolling and pitching at once | 0.3% over | within 0.8% |
| The same, let out by 1 in a hundred | 0.8% under | within 5% |
| In 12 kN of wind, lying over 10 degrees, lifted 0.4 m each way | 1% under | within 2% |
| The weather shroud parts | 1.3% over | the topmast's shroud, 0.5% over |
| Pitching alone, 8 degrees in 3 s | 3% over | 2% under |
| Rolling alone, let out by 1 in a hundred | 3% under | within 2% |

For that last, `snatch.cap` was 17% over. At rest it agrees with `guyed.cap` to 0.4%, and to 0.9% in how far the masthead goes. The finite elements share with it the same ship, the same assumed sizes and the same simple rope, so this shows that the sums are right, **not that a real mast would do the same**.

- **ASSUMED:** the wood is as springy both ways; damping is given, not known, and is the same for quick shaking as for slow; a rope pulls the same going out as coming back.
- **Left out:** the ropes' own weight, which whips too; shear in the spars; what a mast gives in its length; sails, and the wind that a swinging masthead meets; the hull giving under the chainplates; that a parted shroud may strike something.
- **Not for deciding whether a real mast is safe,** nor what to do when a shroud has gone.

## Stage 4zz9: sails that draw, and sails that flog (`lib/sailed.cap`)

Until now the wind on the mast was a push that was given. Now it comes from a sail: a gaff or other fore and aft sail laced to the mast, that draws by how far off the bow the wind is, feels more wind as the mast swings to windward and less as it swings away, and flogs when its sheet is let go or she points too close to the wind.

**A gaff sail of 40 m2 on the schooner's mast** (**the sail's size and all of the mast's ASSUMED**), 8 m up the mast and 5 m deep, the wind 60 degrees off the bow and she lying over 10; the most of its strength that the mast uses:

| Wind | It presses her over | Drawing, steady | Flogging, shrouds set up | Flogging, shrouds let out by 1 in a hundred |
|---|---|---|---|---|
| 6 m/s, 12 knots | 1.0 kN | 3% | 2% | 6% |
| 12, 23 knots | 4.3 | 8% | 3% | 6% |
| 15, 29 knots | 6.7 | 12% | 4% | 7% |
| 18, 35 knots | 9.7 | 18% | 5% | 9% |
| 21, 41 knots | 13.2 | 25% | 4% | 11% |

- **Flogging is far easier on the mast than drawing,** so letting the sheet go does what sailors count on it to do. It is the sail itself that suffers: stage 4e has that.

**A gust from 10 to 16 m/s in one second,** she lying over 15 degrees; 6% used before it:

| The sheet | Strength used, at the most | The weather shroud |
|---|---|---|
| Held | 15% | 10.8 kN |
| Let go as it strikes, running out in 1 second | 6% | 6.1 kN |
| Let go a second after, running out in 1 second | 14% | 10.3 kN |
| Let go a second after, running out at once | 14% | 9.9 kN |

- **A second late is too late for the mast.** It has taken the gust by then: letting go afterwards saves the ship from lying over, not the mast from the blow.

**Rolling with the wind on the beam,** each way in 4 seconds:

| Rolling | No wind | 8 m/s | 12 m/s |
|---|---|---|---|
| 8 degrees | 3% | 6% | 13% |
| 16 | 7% | 9% | 16% |
| 24 | 11% | 13% | 21% |

A sail steadies the ship's roll, as `squall.cap` has it, but here the roll is given, and the wind adds to what the mast bears.

**Sources**

- **Drawing:** the lift and drag that yachts are rated by, [Offshore Racing Congress, 2025](https://orc.org/uploads/files/ORCsy/2025/2025-VPP-Documentation.pdf), table 5.1, the lower set, read through a tool; a second paper that prints the table [agrees](https://strathprints.strath.ac.uk/59980/1/Day_OE_2017_Performance_prediction_for_sailing_dinghies.pdf) but for lift from 60 degrees on, where it has 8 to 11% less, and a quarter less at 150. A gaff schooner's sails count as 0.83 of their height, by [an older edition](https://www.readkong.com/page/orcsy-vpp-2021-documentation-offshore-racing-congress-7279525).
- **Flogging:** its drag was [measured](https://www.researchgate.net/publication/260753108_Tacking_in_the_Wind_Tunnel), 0.2 of the wind's push. How hard it shakes the mast was **not found measured**: it is worked out from the cloth's own weight and how [flags flapped in a wind tunnel](https://arxiv.org/pdf/2602.06237).

**Checks:** the pushes agree with sums worked separately in Python to a millionth, at five angles and swung to windward; at rest the mast agrees with `guyed.cap` to 1.5%; the swaying of a bare mast dies away in the wind as fast as the work done on it says, to 5%. A step takes some 60 millionths of a second, the mast's own included.

- **ASSUMED:** these are yachts' figures. Old flax, cut full, should lift less, so the push here is on the high side. A sheeted sail draws fully from 45 degrees off the bow and flogs altogether at 25, as `crew.cap` has it. Half of what it bears comes on the mast along the luff, a quarter at the gaff, a quarter on the sheet.
- **Left out:** square sails and headsails; one sail blanketing another; the wind being stronger higher up; the halyards' pull down the mast; the air that a flogging sail throws about with it, and its boom and blocks, all of which would shake the mast harder; a gybe, which stage 4zz10 has.
- **Not for deciding whether a real ship or mast is safe,** nor when to let go.

## Stage 4zz10: a gybe (`lib/gybed.cap`)

The wind gets behind a sail, throws its boom and gaff across the ship, and they bring up all at once on the sheet. This follows that: how fast they swing, what the sheet pulls, how hard the boom is bent, and the blow that the mast gets at the jaws of boom and gaff. The sheet breaks if it is pulled beyond what it bears, and the boom then goes out to the shrouds.

**All standing,** as sailors say: from 70 degrees out on one side to 70 on the other, with nobody hauling in. The schooner's mast, a gaff sail of 40 m2, a boom 5 m long and 120 mm thick, a sheet of 20 mm manila or so in three parts (**all ASSUMED**). Two figures each: with none of the air that swings with the sail to be stopped, and with all of it.

| Wind felt | The boom's end goes | From one side to midships | The sheet pulls the boom | The boom's strength used | The mast's |
|---|---|---|---|---|---|
| 6 m/s, 12 knots | 7 m/s | 2.4 s | 10 to 16 kN | 16 to 36% | 3 to 9% |
| 8, 16 knots | 10 | 1.8 | 15 to 24 | 23 to 54% | 5 to 14% |
| 10, 19 knots | 12 | 1.4 | 21 to 33 | 32 to 73% | 8 to 19% |
| 12, 23 knots | 15 | 1.2 | 27 to 43 | 41 to 94% | 11 to 25% |

**What makes it easier or harder,** in 10 m/s:

| | The sheet pulls the boom | The boom's strength used | The mast's |
|---|---|---|---|
| All standing | 21 to 33 kN | 32 to 73% | 8 to 19% |
| The boom hauled in to 10 degrees first, and brought up at 15 on the other side | 19 to 26 | 25 to 48% | 7 to 13% |
| All standing, on rope that stretches only 4 in a hundred | 33 to 46 | 51 to 102% | 10 to 30% |
| All standing, on rope with twice the give of manila | 12 to 20 | 19 to 43% | 7 to 12% |

- **The boom is in more danger than the mast.** On stiff rope it could break in a wind of 19 knots.
- **Rope that gives spares everything:** twice the give takes two fifths off the pull.
- **Hauling in first spares the boom and the mast more than the sheet,** which has less leverage near midships.

**Too hard, against what was measured.** On a 32 foot catamaran, gybing in up to 15 knots pulled the sheet [1.4 times as hard](https://www.practical-sailor.com/sails-rigging-deckgear/be-careful-with-boom-brakes/) as the most that it had to going to windward, and 2.5 times with rope that hardly gives. Her size and gear are not all given; sums on a boat made up to be like her came to three to five times what that was reckoned to be. The gauge read [twice a second](https://www.practical-sailor.com/sails-rigging-deckgear/tools-to-tame-the-jibe/), and this blow is over in a tenth of one, so it may have missed the top; or a real sail and boat give more than these do. **Take the figures for the most that a gybe could do.** That the stiffer rope pulls harder, and by how much, agrees better: 1.8 times there, 2.2 in those sums.

**Checks:** against the same followed in fourth-order steps in Python, five gybes: how fast it swings to a ten thousandth, the sheet's pull and the boom's bending to two thousandths. These test the arithmetic, not the gybe.

- **ASSUMED:** boom, gaff and sail swing as one; the push on a sail at an angle, by a rule for flat plates whose source was not opened; the air that goes with it, textbook for a stiff plate. The sheet gives back 0.6 of the work, as [braids of manila](https://www.sciencedirect.com/science/article/pii/S2214509525000154) did.
- **Left out:** that the gaff goes first and the sail twists, so that a real gybe begins sooner and with less wind behind it; a boom that lifts; the give of the boom, the blocks and the hull; a crew who let the sheet run.
- **Not for deciding whether a gybe is safe.** People are killed by booms and sheets: this says nothing of where to stand.

## Stage 5: marks to be drawn (`lib/marks.cap`), and a demonstration

A `Blemish` is what a renderer needs: what kind it is, how deep, wide and long, how high and broad the metal or fibre stands along its edges, the angle to the grain, whether the paint is cut through and how broad the bare strip is. Numbers only. Kinds: groove, flakes, dent, rubbed, crack, broken through, tear. Filling one in allocates nothing.

`pictures.sh` draws the demonstration with the path tracer of #1222, from the marks alone: the same steel point, then the same timber post, dragged with 200 N (the weight of 20 kg) over jarrah, copper, brick and glass, left to right.

![Close: 36 mm of each slab](images/drag_close.jpg)
![The whole slabs, 200 mm long](images/drag_wide.jpg)

| 200 N | Steel point | The post's grit, at the deepest |
|---|---|---|
| Jarrah, dry | groove 0.98 mm deep, 2.4 wide | 0.050 mm: as far as it stands out |
| Copper, soft | groove 0.41 mm deep, 1.0 wide, edges raised 0.11 | 0.038 mm |
| Brick, soft | groove 1.44 mm deep, 3.6 wide | 0.050 mm: as far as it stands out |
| Glass | flakes 0.21 mm deep, 1.2 wide | flakes 0.032 mm deep |

Grooves are drawn no deeper than they are. The program writes PNG; the two JPEGs here were made from those by an outside tool, to keep the repository small. The post's smooth face wears off less than a thousandth of a millimetre, which cannot be seen.

- **ASSUMED:** the point is hardened steel, 7,500 MPa, standing 3 mm out. Mild steel is softer than glass and the library says it would not scratch it. The post is jarrah with 40 grains of quartz grit standing 0.05 mm out, carrying 0.6 of the load.
- **From assumed figures:** the hardness of copper and brick, and the toughness of brick and glass. Brick's hardness is the shakiest, taken as three times its crushing strength.
- **Drawn by choice, not worked out:** colours, grain and mottling, unevenness of the flakes, and that a fresh scratch is paler. Glass is drawn dark and opaque. It is not mistakable for a photograph.
- None of the four has been compared with a real scratch.

[Keel's Acceptable Use Policy](../keel-k7/ACCEPTABLE-USE.md) applies. No armour, projectiles, fragments, explosives or blast, and no human or animal tissue, belong here.

## Precious metals, stones and real cloths (`lib/precious.cap`, `lib/cloths.cap`)

For clothes and jewellery. They are kept off `every_stuff()`'s list, so `FIGURES.md` does not show them; `every_precious()` and `every_cloth()` do. All of it was read through a page summariser, not in the originals.

- **Metals:** gold of 24, 22, 18 and 9 carats, silver, and platinum with iridium. Pure gold and silver have refractive index and extinction for red, green and blue, worked out from [a curve fitted to Johnson and Christy's measurements](https://arxiv.org/pdf/1612.06925). **Platinum's are ASSUMED:** the constants of Rakic's curve were remembered, not read. The carat golds' colours are missing.
- **Stones:** diamond, sapphire, ruby, emerald, rock crystal, onyx, opal, natural pearl and jet: density, refractive index and Mohs hardness, and dispersion for the clear ones. How strongly each absorbs its colour is missing. Diamond's stiffness is missing because it is past the library's limit.
- **Cloths:** six silks from [Hu and others, 2020](https://revistaindustriatextila.ro/images/2020/1/010%20XINRONG%20HU_Industria%20Textila%201_2020.pdf), and seven wools, cottons and mixtures from [Gider, 2004](https://repository.lsu.edu/gradschool_theses/3902), all measured on the Kawabata machines. Chiffon and organza have a merchant's weight and nothing else. Nothing measured was found for velvet, tulle, lace, cloth of gold, brocade, moire or fur, nor for vitreous enamel.

**Hung by `keel-cloth` from these figures alone,** its drape against the laboratory's, in points of 100 (run once by hand, on `lane/keel/cloth`):

| Silks | Ours | Measured | Others | Ours | Measured |
|---|---|---|---|---|---|
| Satin | 76 | 50 | Wool tweed | 48 | 46 |
| Light satin | 59 | 37 | Wool and polyester tweed | 56 | 48 |
| Pearl satin | 58 | 37 | Silk and wool tweed | 57 | 46 |
| Taffeta | 52 | 64 | Satin-backed serge | 31 | 44 |
| Crepe de Chine | 32 | 26 | Flannel | 72 | 64 |
| Crepe georgette | 34 | 58 | Cotton satin | 67 | 71 |
| | | | Cotton crepe | 73 | 57 |

The wools and cottons miss by 9 points on average, as the cloth library already did. **The silks miss by 19,** and it is not known why. Their friction in bending is misprinted in the paper, so half the bending stiffness was guessed for it; the paper's drape test may also not be the one the solver copies.

## Tall ship replicas (`lib/replicas.cap`)

European oak, celery top pine and Monterey cypress, with weight, bending, stiffness and crushing green and dry, for the replicas built in Australia. `replicas_checks` compares one derived figure with a measurement.

| | Dry, kg/m3 | Green | Soaked through | Bending, green and dry, MPa |
|---|---|---|---|---|
| European oak | 655 to 713 | 977 | 1,180 | 61.6; 86 to 94 |
| Celery top pine | 650 | 1,050 | 1,184 | 69; 98 |
| Monterey cypress | 480 | 820 | 1,136 | 53; 74 |

- **Soaked through** is worked out: every pore full of water. A ship's planks lie somewhere between green and this.
- **ASSUMED:** that green European oak crushes at half what it bears dry. No test of it was found.
- **Duradon sailcloth:** weights only, 450 to 640 g/m2. Its makers publish no strength.
- **Ship's flax canvas:** no test of canvas by its naval numbers was found. The library's flax canvas comes from two lighter cloths, 214 and 287 g/m2.
