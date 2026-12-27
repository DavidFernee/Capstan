# Keel fire

**Status:** experimental prototype, stacked on #1358. **A simulation, for games and learning. Not for real fire decisions, firefighting, planning or safety.**

How things burn, how much water puts them out, and how a bushfire crosses country in changing weather. All of it Capstan, in whole numbers, so the same fire burns the same way to the last bit. The page's drawing is JavaScript.

```
research/keel-fire/check.sh          # after `make native`; about two minutes on four cores
research/keel-fire/web/build.sh      # the page, in build/page; needs ziglang 0.13.0
```

| File | What it has |
|---|---|
| `lib/water` | A burning surface and a hose; the edge of a ground fire; peat; a battery; a pool of fuel |
| `lib/cases` | A camp fire, sofa, pallets, car, room, house and hay shed. Sizes ASSUMED |
| `lib/weather` | What air and rain do to dead grass, litter and heath |
| `lib/spread` | How fast fire runs in forest, grass and heath; its power, flames and embers |
| `lib/country` | The bushfire on a grid of ground: any wind, slopes, rain, water laid in its way, embers |
| `lib/valley` | An invented valley to burn |
| `lib/fauna` | Kangaroos, wallabies, koalas, wombats, echidnas and emus that notice the fire, flee, double back or shelter |
| `lib/inside` | Heat, smoke and air in rooms, through doors, windows and roof openings, with wind on them |
| `lib/goods` | Goods that catch, burn, flash over and are hosed; roof steel that gives way |
| `lib/quick` | The same fires fast enough to run a million of them |
| `programs/room_tests`, `programs/goods_tests`, `programs/flat_fires` | Those beside about 90 real fires: [ROOMS.md](ROOMS.md) |
| `programs/real_fires` | 26 real fires in Victoria, California and Western Australia beside the model: [REAL-FIRES.md](REAL-FIRES.md) |

## How water is worked out

A burning surface holds heat and is given more by its own flames. Water takes heat as it boils. So there is a flow below which no amount of water is enough, and above it a fast attack uses less water than a slow one. Two numbers, the heat held (634 kJ/m2) and given back (3.96 kW/m2), were set from six burning wood piles. A third, the share of the water that reaches what burns in a room (0.55), was set from six furnished rooms. Shares for other things are ASSUMED.

These are floors for a near perfect attack. Real crews use many times more: the model says about 20 litres for a car, and a fire chief says 2,000 to 4,000.

## How far off it is

| Against | Result |
|---|---|
| **Fires in rooms, 52 the model was not set from** | **hottest moment 14% out on average, smoke's height 10% of the room; [how that was scored](ROOMS.md)** |
| Nine wood piles the model was not set from | litres 24% out on average, 50% at worst |
| 21 beds of pine needles, not used | depth of water 51% out on average, 159% at worst |
| 5 beds of spruce slash, not used | 30% out on average, 52% at worst |
| An exercise house, not used | 49 L against 60; 113 s against 140 |
| The same house with a hose three times weaker | the model says it never goes out; it took 15 minutes |
| Burning goods in a large hall | **out: 16 L against 68 to 79** |
| 120 figures in CSIRO's forest tables | all within 0.01 km/h |
| A fire's head after 11 minutes, in twelve winds | 3 to 6% behind the grass model's own speed |
| **26 real fires** | **distance 44% out on average; 22 within a factor of two** |
| **four of them, found after the model was finished** | **35% out, all too slow, all within a factor of two** |
| wet forest, grass under open forest, pasture eaten bare | as published; only the bare pasture has met a real fire (Deans Marsh, 1983) |
| 4 real fires in California | 28% out on average |
| Animals caught, of 88 whose home ground burnt on two days of severe weather | 3 (3%); published, 7% (2 to 21%) |
| The same on a mild day | 0 of 6; published, 2% |
| A road 10 m wide in front of a fast grass fire, 20 tries | crossed every time with no wait, as CSIRO saw above 5 km/h |
| A road 5 m wide in front of a slow one | crossed in 9 of 20; published fires waited up to 10 minutes. No count to compare with |
| A new grass fire's first 20 minutes | 49% as far as at full speed, as Van Wagner's curve gives |
| Kilmore East, 7 February 2009, noon to 4 PM | 26.5 km against 21.9. Hour by hour 69%, 49% and 50% too fast, then 27% too slow |

The limits on the average errors in `fire_checks` were set after seeing the first results, so they guard against getting worse and are not targets that were met. In Kilmore's first two hours the real fire was in grass and mixed country; the long grass model gives 18 km/h there, about four times too fast. The model knows nothing of rough gullies, broken fuel or long-distance spotting.

**ASSUMED, not published:** how much rain fuel catches and how fast it dries; how poured water dries; how water slows a fire it is not enough to stop, and all stopping by water above 2,000 kW/m; how many embers fly, scatter and take; how long a spot flames; every size and share in `lib/cases` but the room's; both ends of the battery's range. A cell that is all bare stops a fire that throws no embers; a road or creek narrower than a cell goes in `road`, and fires get over it by chance (Wilson 1988, two of its numbers from memory of the paper). The invented valley on the page still has its road as bare cells.

How far off each animal notices, how fast most of them go, how it weighs its ways out and how much heat it bears are ASSUMED too. The published deaths are for animals of many kinds, mostly in fires smaller than the great ones; three deaths are too few to prove the rate right.

**Not here yet:** real plants, fire's own wind, crown fire as a thing of its own, houses catching (WUI), smoke as a hazard, sound.

## Sources

- Sardqvist, *Manuell brandslackning med vatten*, Lund University report 3106, 1999: wood piles, rooms, exercise house, hall. https://lup.lub.lu.se/search/files/4905619/1266413
- Hansen, *Estimating the amount of water required to extinguish wildfires*, 2012, with Stechishen and Little's tests of 1971. https://www.diva-portal.org/smash/get/diva2:588138/FULLTEXT01.pdf
- Peat: *Laboratory study on the suppression of smouldering peat wildfires*, IJWF 2021. https://publish.csiro.au/WF/fulltext/WF20117
- Batteries, 300 to 20,000 US gallons reported: Yuan and others, 2023. https://stacks.cdc.gov/view/cdc/215648/cdc_215648_DS1.pdf ; cars: https://www.ctif.org/node/2042
- Forest: Cruz, *The Vesta Mk 2 rate of fire spread model: a user's guide*, CSIRO 2021, and CSIRO's Spark model library for forest, grass (Cheney, Gould and Catchpole 1998) and heath (Anderson and others 2015). https://research.csiro.au/spark/resources/model-library
- Roads and firebreaks: Cruz and others 2024, https://publish.csiro.au/WF/fulltext/WF24095 ; Wilson 1988, https://cdnsciencepub.com/doi/10.1139/x88-104 , with one worked case from New Zealand's fire behaviour toolkit, https://scion.contentdm.oclc.org/digital/api/collection/p20044coll13/id/23/download
- Noble, Bary and Gill 1980: drought factor and spotting distance.
- Animals: deaths, Jolly and others 2022, by way of the NESP factsheet; koala speeds, Gaschk, Frere and Clemente 2019, https://journals.biologists.com/jeb (jeb207506); the 7 kW/m2 rule, Butler and Cohen 1998 (WF9980073), used from memory of the paper; behaviour, Nimmo and others (The Conversation, CSU).
- How a new fire builds up: nine tenths of full speed after 30 minutes, Van Wagner 1985, with field times of 15 to 48 minutes, all in McAlpine, *Acceleration of point source fire to equilibrium spread*. https://scispace.com/pdf/acceleration-of-point-source-fire-to-equilibrium-spread-3my4fuh28n.pdf
- Cruz and others 2012, *Anatomy of a catastrophic wildfire*: Kilmore East's speeds and weather. https://www.academia.edu/13961249

Every source was read through a web reader's extract, not from the page image: check a figure against its paper before publishing it.
