# Keel digital twins, beginning with the Royal Australian Navy

**Status:** experimental prototype, stacked on #1219. First increments towards gates KS1 and KS2 of [Keel Science](../../docs/KEEL-SCIENCE.md). Not a supported contract.

**Unofficial.** Made from published figures. No part of it is the Navy's, Defence's or a shipbuilder's, and none of them has seen it. Not for navigation, design, stability, maintenance or operations. Read [SCOPE.md](SCOPE.md) before adding anything.

![The fleet to one scale](images/fleet.jpg)

Two things are being built here: **libraries** that make each new twin quicker to make than the last, and **ships** that prove them. All of it is Capstan, compiled by the native compiler. It uses the Capstan mesh, material and noise libraries of #1219 and Shroud's pixels, text and PNG writer. It uses no C host, shader, graphics driver, JavaScript or Python. `check.sh` is a shell script that starts the compiler, because `run()` cannot yet start a program.

## Libraries

| Library | What it does |
|---|---|
| `science/real` | Real numbers without floating point: the same answer on every machine |
| `science/quantity` | Length, mass, speed, force, power and so on as sealed types. Adding tonnes to metres does not compile |
| `science/evidence` | `Published`, `Assumed`, `Observed`, `Estimated` and `Simulated` are unrelated types. A simulation cannot be passed off as a measurement |
| `ship/form` | A fair hull fitted until it displaces the published weight; its volume, wetted surface, centres and waterplane |
| `ship/resistance` | Holtrop and Mennen's resistance method, with the limits it is good for |
| `twin/asset` | A class as a model. Checks published figures against each other and says which it set aside, and why |
| `twin/telemetry` | Judges each report once: duplicate, late, impossible, stuck |
| `twin/condition` | Estimates growth on the hull, with its uncertainty, and notices when something real has changed |
| `twin/synthetic`, `twin/trial` | A ship that never sailed, whose true state is sealed. It is given only in exchange for an estimate, to mark it |
| `yard/yard` | A ship described as a short list of parts: houses, bridges, masts, funnels, decks, cranes, numbers. The library lays the plating, both sides, windows, doors, rails and boot top |
| `water/sea` | Open water for any vessel, by wind speed. #1219's sea carried from its C host and shaders into Capstan |
| `render/scene`, `render/light` | A renderer on the processor: sun, sky from fourteen directions, shadow, reflection, sea and haze |

**A new ship** needs one entry in `navy/fleet.cap` (published figures, each with its source) and one in `navy/ships.cap`: 410 to 940 characters a class. HMAS *Castlemaine* in #1219, modelled by hand and in more detail, took 16,763. The hull that is drawn is the hull that is calculated.

## What the models say

Speeds are foretold from published dimensions and power, with one efficiency (0.65) chosen for every ship before any comparison. None was fitted to the published speed.

| Class | Published, knots | Foretold | |
|---|---|---|---|
| Hobart | 28+ | 28.7 | |
| Anzac | 27 | 27.6 | |
| Canberra | 20+ | 21.7 | Beam over draught just outside the method |
| Evolved Cape | 26 | 24.2 | Outside the method: she is starting to plane |
| Arafura | 20 | 22.3 | 11% high, not explained |
| Huon | 14 | 15.9 | 13% high, not explained |
| Choules | 18 | 19.2 | A ceiling: only total generating power is published |
| Supply, Leeuwin | 20, 14 | none | No driving power published by the Navy |

The models also found published figures that do not agree. Hobart's draught is printed as 7.2 m and as 5.17 m; a hull of her weight, length and breadth cannot float at either, so 7.2 m must reach below the hull and 5.17 m belong to a lighter condition. The Cape class's 3.1 m has the same trouble.

## The twin on trial

![Estimate against truth](images/twin.jpg)

A synthetic ship sends a report every ten minutes for 180 days. Some are lost, late, repeated, wild or stuck. Her hull fouls, and on day 100 it is cleaned without the twin being told.

| 24 voyages not used in setting it up, four hull forms | |
|---|---|
| Truth inside two standard deviations | 97.3% of 4,166 days (lowest form, Arafura: 91%) |
| Mean error | 2.0% of clean friction |
| Unannounced cleanings noticed | 24 of 24 |
| False alarms before the cleaning | 1 |

It reads about two points low, because the hull is already fouling in the week taken as its baseline. That is inside the stated doubt but it is a bias. The first version was worse: 4.5 points low and sure of itself, with the truth inside its band on 4 days in 174.

## Speed and quality of drawing

![Anzac class at 16 knots](images/anzac.jpg)

One processor core, 1360 x 768, four samples where an edge passes. Built and lit from nothing, then drawn:

| | Build and weld | Light, sky and sea tables | Picture |
|---|---|---|---|
| Anzac, first version | 58 ms | 138 ms | 3,987 ms |
| Anzac, now | 61 ms | 464 to 481 ms | 2,083 to 2,650 ms |

The tables are made once for a ship and a wind, then serve every picture. This is for stills and reference pictures, not live display. The first version had neither #1219's sea nor a bow wave.

## Checks

`make native`, then `research/keel-twin/check.sh`. Results on this source:

| Check | Result |
|---|---|
| Holtrop and Mennen's published example (1982) | Total resistance 1,793.4 kN against 1,793.3; every part within the paper's rounding or 0.1% |
| Numbers, units, fleet, reports, trials (`programs/checks.cap`) | 43 pass |
| Visibility, sea and yard (`programs/draw_checks.cap`) | 24 pass. Mean square slope of the sea is 5 to 22% above Cox and Munk's measurements at 5, 7.5 and 10 m/s |
| Programs the compiler must refuse (`refused/`) | 8 of 8, each for the reason given |

Only the native x86-64 route was used. The C back end was not run against it, nothing is proved in HOL, and the repository's full suite was not run. None of this is connected to CI.

## Known faults

- Upperworks are laid out by eye from general knowledge and are not surveyed. Masts, funnels and the Hobart radar tower are the roughest.
- Hull lines between the published figures belong to a family of curves, not to the ships.
- The sea is flat in outline: it has slope and roughness, but nothing rises and falls, and ships do not pitch or roll.
- Bow waves are plain strips. The ensign lacks the Union Flag's crosses and the stars.
- `MAX_FRAME_LINES` is repeated in `programs/sheets.cap` because Shroud's text cannot be used without its layout.

What comes next, and how far there is to go, is in [PROGRAMME.md](PROGRAMME.md).
