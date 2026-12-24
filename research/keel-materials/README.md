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

- **Twenty properties**, each with one fixed unit: density; stiffness; strength in tension, compression, shear and bending; hardness; toughness; stretch at breaking; thermal expansion and conductivity; and, for ground, friction angle and cohesion.
- **A missing figure is `none`, never nought.** A figure is sealed: a program cannot read it without meeting the case where it is missing.
- **Along and across the grain, dry and wet, loose and packed** are kept apart. Timber never answers for one with the other. Metal, stone, glass and rubber are taken as the same wet as dry, which is not true of porous stone and brick.
- **Every figure says where it came from.** One with no source, below nought, over 1,000,000 or outside its own range is refused: it reads as missing and says why.

`known()` allocates a little, so it is for setting up and not for a physics step.

## Stage 2: the materials (`lib/stuffs.cap`, `lib/origins.cap`)

Thirty-four: eight timbers, seven metals, sandstone, granite, limestone, basalt, brick, concrete, glass, rubber, leather, two ropes, canvas, wool, and six kinds of ground. [`FIGURES.md`](FIGURES.md) lists every figure, its source and what is missing: **215 published, 120 ASSUMED, 190 missing**.

**What counts as published.** Only a figure whose page was opened for this work, or whose table was seen in a search engine's extract, which its source then says. Many of the metals' are of the second sort, from makers' and property sites. Figures believed to be in a standard or handbook that nobody opened are ASSUMED, name the book, and say "to be checked".

- **Well sourced:** the timbers' density, bending, stiffness, crushing and hardness, green and dry (but Huon pine); the four rocks, measured by the US Bureau of Mines, with one standard deviation either side; glass; most of mild steel, bronze, copper and aluminium; friction angle and density of most ground; manila rope.
- **Mostly assumed:** wrought and cast iron beyond strength and stiffness, lead, brick but for its density and class, concrete, rubber, leather, hemp, canvas and wool.
- **One quarry is not another.** The basalt is Dresser basalt at 440 MPa, about as strong as rock gets. Melbourne's bluestone will be weaker, and nothing was found for it. The limestone is Salem, an Indiana building stone.
- **Not here:** mortar of any kind, Baltic pine, slate, clay tile, corrugated iron and early concrete, which the buildings session has asked for.
- **Huon pine** has no published strength here, only its group, S6 green. Hoop pine is S6 too and breaks at 48 MPa, so 48 is used, ASSUMED. `timber.cap` assumes 62.
- **Strength across the grain** is published for white oak only. `timber.cap` assumed a fifth of the strength along it for jarrah; oak's ratio is 0.19 green, which supports that, and 0.14 dry.

**For the physics session.** `jarrah_stuff()` in the WET state and `huon_pine_as_in_timber_cap()` give the figures in `research/keel-physics/lib/timber.cap` to the last bit. There are eight, not seven. `check.sh` compares them with the file itself.

## Stage 3: pairs (`lib/pairs.cap`)

```java
Pair p = pair_of(copper_stuff(), mild_steel_stuff());      // either way round
p.figure(DRY, GRIP_STILL)                                  // published, or missing
p.or_estimate(WET, GRIP_STILL)                             // published if there is one, or else a guess marked ASSUMED
```

Grip still and moving, bounce, rolling resistance and wear, each dry, wet and greased.

- **Only grip has published figures,** 285 of the 8,925 a full table would hold, nearly all timber on metal, on glass or on timber. They come from compilations, not from the experiments behind them.
- **Bounce, rolling resistance and wear are all guesses by kind of material.** Bounce does not yet fall with speed, though real bounce does.
- **Where it is bad:** the Wood Handbook gives 0.3 to 0.5 for smooth dry timber moving on something smooth and hard. An experiment on timber on steel ([Villar-García 2022](https://doi.org/10.3390/f13071078), chestnut; not read in full) measured 0.17. The library keeps the Handbook's; 0.4 is 135% over that experiment.

## Stage 4: under load (`lib/load.cap`)

Plain functions of force, shape and strength that know nothing of ships. Each states its units; none allocates, but the four that make a shape or a `Bite`, for setting up. A call takes about half a microsecond on one core here.

| | |
|---|---|
| Bend, stretch, buckle | `bend_stress`, `bend_give`, `bend_breaks`; `pull_stress`, `pull_give`, `pull_breaks`; `coil_stiffness`; `euler_load`, `column_breaks` |
| Touch, dent | `touch_radius`, `touch_sinks`, `touch_pressure` (Hertz); `dent_ductile`, `pressed_in` |
| Score, wear | `drag_ductile`, `drag_fibrous`, `drag_brittle`; `worn_ml`, `worn_deep` (Archard) |
| Crack, shatter, tear | `crack_runs`, `crack_safe`, `crack_starts`; `pane_stress`; `sheet_tears` |
| Crumble | `ground_holds`, `slope_safety`, `cut_stands`, `ground_bears`, `ground_sinks` |

- **A hard point sinks no deeper than it stands out.** After that the smooth face round it bears the rest, and `Bite.left_over` says how much. How far it stands out belongs to the object.
- **Each kind fails its own way:** metal heaps up along a groove, fibres tear, and brittle things flake once the point is pressed past the load that starts a crack.
- **Range:** products are worked as logarithms, so a 0.2 mm wire and a ship's beam use the same function. An answer over 30,000 million comes back as `FULL`. Nothing here stops the program.

**Against textbooks:** beams, a rod, a pipe, a coil spring, Euler, Rankine, Archard, a pane, a crack, a footing and a cut in clay agree with separate floating-point arithmetic within 60 parts in a million, and Hertz's approach within 1,002, which is rounding at 3.5 thousandths of a millimetre. `timber.cap`'s own functions agree within 40. A heap of sand poured on a table settles at its angle of friction within 130 parts in a million; that shows the rule is applied rightly, not that real sand does so.

**Against measurement, where it is bad.** Janka's test is a dent: a ball 11.28 mm across pressed in to its middle. For white oak, whose strength across the grain and Janka hardness are both published, `timber.cap`'s dent rule says 1,480 N dry against 6,000 measured (75% low), and 920 N green against 4,700 (80% low). The rule leaves out the help of the fibres round the dent and the wood's stiffening as it is crushed. **So dents from small hard things come out several times too deep.** It should be better for something broad, such as a pile or a rock, but nothing here tests that.

**Still crude:** the shares of a groove that heap up or tear are ASSUMED. For cracks in brittle things, the form of the formulas was checked in [Lawn 1984](https://pmc.ncbi.nlm.nih.gov/articles/PMC6692287), but their three constants are from memory: the papers that give them could not be opened. Damp, which that paper says can lower the load that starts a crack a hundredfold, is left out. They are for a point pressed, not dragged. No creep, fatigue, rate of loading, temperature, rot or rust. Beams carry one load, at the worst place.

## Stage 5: marks to be drawn (`lib/marks.cap`), and a demonstration

A `Mark` is what a renderer needs: what kind it is, how deep, wide and long, how high and broad the metal or fibre stands along its edges, the angle to the grain, whether the paint is cut through and how broad the bare strip is. Numbers only. Kinds: groove, flakes, dent, rubbed, crack, broken through, tear. Filling one in allocates nothing.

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
