# Fires in buildings: how the model was made and how far off it is

**A simulation, for games and learning. Not for real fire decisions, firefighting, planning or safety.**

`lib/inside` works out the heat, smoke and air in rooms. `lib/goods` burns things in them. `lib/quick` gives nearly the same answers, fast enough to run very many fires. Everything printed below comes from `programs/room_tests` and `programs/goods_tests`.

## Heat and smoke

Four numbers in `guesses` were set by looking at real fires: how much more air a tipped flame draws in, how much smoke is dragged down at a doorway, how much slides down cold walls, and how much heat moving gas gives a surface. They were set on 33 of Steckler's 55 steady fires, on tests 1 to 5 of the NIST/NRC series, and on two of the NBS suite. The list of fires to keep back was written before the first run.

| Fires never used for tuning | Ours, average miss | CFAST, a well known model by NIST |
|---|---|---|
| 22 of Steckler's: heat of the smoke | 8% | |
| the same: flow through the door | 6% | |
| the same: height of the smoke | 5% of the room | |
| 30 other fires (31 curves): hottest moment | **13%** | 22% |
| the same: average heat | **17%** | 26% |
| the same: height of the smoke | 10% of the room | 12% |

**Read this first.**

- Those are the scores after two changes made once the kept back fires had been seen. The first and only blind run gave 17%, 20% and 10%. The changes put in physics that was missing (hot smoke holds more heat for each degree, and it shines out through openings), found because a different test, NISTIR 4625, came out far too hot. The four numbers were not touched, but the lower figures are no longer blind.
- We had seen the measured curves as pictures in the source before the first run, though not our own answers for them.
- CFAST's figures are what its own guide prints for it.
- Ours runs hot: by 7% at the hottest moment, on balance. Worst are the UL/NIST fires under roof vents (up to 52% too hot; what their walls were made of is ASSUMED), and a sofa fire, where the smoke comes 32% of the room's height too low.
- The gas is never let past 1,227 C, a cap chosen by us. The model reaches it in small rooms burning flat out, where NISTIR 4625 measured about 800 C.

## Goods: catching, walking, flashing over

A fire's edge walks across goods at a speed of its own, faster as heat falls on what lies ahead. Nothing in the code says "flashover": it is what happens when the heat falling nears what the goods need to catch.

| Test | Real | Ours |
|---|---|---|
| Ulster 1, cribs in a hall 15 x 9 m, 85 m2 open | middle at 43 min, gone at 81, 5.9 to 8.1 MW | 36 min, 87 min, 6.7 MW |
| Ulster 2, 30 m2 open | gone at 82 min, no flashover | 84 min, no flashover |
| Ulster 3, 9.6 m2 open | walked, then flashed over; over at 111 min | walked, then flashed over; **gone at 61 min** |
| x-ONE, 35.5 x 10.8 m | far end at 12 to 15 min, 70 MW, gone at 25 | 16 min, 73 MW, 29 min |
| Fire that takes the smoke up 500 C, five rooms | rule from over 100 tests (McCaffrey and others) | 5% apart on average, 11% at worst |

How fast the cribs' edge walks, and how much heat they need to catch, were set from Ulster 1 and 2 with the outcome of the third already known. x-ONE's fuel was set to suit x-ONE, so its row shows only that the model can do it. So this part is **checked, not proved**: it needs a hall fire that it has not seen.

## Water

Water that boils in the smoke cools it and thins its air. Water on what burns takes heat from the surface against what the smoke and flames give back, with the two numbers `lib/water` already had.

| NISTIR 4625, nine burning cribs in a small room | Real | Ours |
|---|---|---|
| 16.3 L/min | does not control it | never out |
| 36.5 L/min | just controls it | out after 108 s |
| 79 L/min | puts it out | out after 48 s |

ASSUMED, before the first run and not changed: half the water boils in the smoke, and 0.3 of the rest reaches what burns. The real shares in a big building are not known, and matter more than anything else here.

## Wind through a building

NIST TN 1618 blew a large fan at a flat's bedroom window with a roof vent open at the far end. The push used is what built up in the flat with its way out shut. No number was set from this, and it was right on the first run or not at all.

| | Fan at 1,500 rpm: real, ours | Fan at 2,500 rpm: real, ours |
|---|---|---|
| Bedroom | 42 Pa, 40 | 98 Pa, 106 |
| Hall | 32, 30 | 71, 80 |
| Living room | 29, 25 | 66, 66 |
| Air out of the vent | 1.8 m/s, **3.5** | 3.7 m/s, **5.7** |

The pressures are within 15%. The vent runs well over what was measured there. The report's own window readings are more than twice its vent readings for openings of nearly the same size, and ours falls between the two, so we cannot say which is right.

## The quick version

`known` burns 16 steady fires in the detailed model of one building, which takes about 0.7 s. Each run then looks up the smoke instead of working it out. A run of 72 minutes takes about 2.4 ms, or about 400 a second on one processor core: a million runs in about 40 minutes.

Beside the detailed model in 24 invented buildings, each with a hose that arrives late and a roof that may open:

| | Average miss | Worst |
|---|---|---|
| Floor area burnt | under 1% | 5% |
| Hottest moment | 8% | 42% |
| Heat given in the hour | 9% | 64% |

The worst are small, shut up buildings after flashover. That is how far it is from the detailed model, on top of how far that is from real fires.

## Left out

- The hottest gas right over a fire is used for roof steel and nowhere else. One temperature for a whole hall's smoke is a stretch above about 1,000 m2; no test here is that big.
- Sheet roofs that burn through, plastic roof lights, walls falling, sprinklers, explosions, and fire spreading from one room's goods to the next room's but by its smoke.
- Roof steel has not been compared with any test. `beam` heats bare steel by weight over heated face.
- Wind has been compared with cold air only, below. The same flat's eight wind driven fires have not been run.
- Smoke as poison.

## Sources

- Steckler, Quintiere and Rinkinen 1982, NBSIR 82-2520. https://nvlpubs.nist.gov/nistpubs/Legacy/IR/nbsir82-2520.pdf
- Peacock, Reneke and Forney, the CFAST validation guide, NIST TN 1889v3: the measured curves, read off its drawn lines by `tools/read_curves.py`, and CFAST's. https://nvlpubs.nist.gov/nistpubs/TechnicalNotes/NIST.TN.1889v3.pdf
- The rooms and fires behind them: NIST SP 1013-1 (NIST/NRC), NBSIR 88-3752 (NBS), NCSTAR 1-5B (WTC), GRS-227 (VTT), J. Res. NIST 96, 411 (furniture).
- Madrzykowski and Kerber, NIST TN 1618: wind. https://nvlpubs.nist.gov/nistpubs/Legacy/TN/nbstechnicalnote1618.pdf
- Stroup and Evans, NISTIR 4625: the hose tests. https://nvlpubs.nist.gov/nistpubs/Legacy/IR/nistir4625.pdf
- Ulster's three: https://orbi.uliege.be/bitstream/2268/294800/1/TRAFIR_FinalReport_revised.pdf and https://pure.ulster.ac.uk/ws/files/223294688/fire-08-00244.pdf . x-ONE: https://link.springer.com/article/10.1007/s10694-021-01162-6 . Both read through a web reader's extract. The sill and head of Ulster 2 and 3's openings are not given there and are ASSUMED.
- Plumes, flame height, ceiling jets, openings, conduction, 13.1 MJ/kg of oxygen and the flashover rule: Heskestad, Alpert 1972, Emmons, Huggett 1980, and McCaffrey, Quintiere and Harkleroad 1981, used from memory of the published equations.
