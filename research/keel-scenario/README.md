# Keel scenario

**Status:** experimental prototype. **A simulation, for games and learning. Not for real fire decisions, firefighting, planning or safety.**

A fire scenario as a table of figures, run many times over with values drawn from a seed. All of it Capstan, in whole numbers, so the same seed gives the same run on every machine. The first scenario is a fire in a joinery works that does not exist.

```
research/keel-scenario/check.sh          # after `make native`; about a minute
```

| File | What it has |
|---|---|
| `scenarios/*.csv` | A scenario: 46 figures, each with a low, a likely and a high value, its kind (published, guess, fitted, invented) and source |
| `lib/scenario` | Reads a table and draws one run's values from a seed |
| `lib/premises` | The building on fire, from keel-fire's rooms, smoke and flashover (`research/keel-fire/lib/quick`) |
| `lib/records` | What published records of real fires say |
| `programs/fit_london` | How the three fitted figures were set |
| `lib/callout` | One run: found, trucks sent, tanks, hydrants, a dam, the electric truck's battery and diesel |
| `programs/many_runs` | Many runs, their spread, and which figures matter most |
| `programs/records` | The model beside published records of real fires |
| `programs/berlin` | The electric truck's energy beside eleven recorded calls |

## How far off it is

It is **not accurate yet**. Three figures were set by London's records alone: `reach` (the share of water that boils on what burns), `damp` (water on each burnt square metre once the flames are out) and `covers` (how much fire a crew gives one jet). `programs/fit_london` tries 48 mixes, and several score nearly alike. The one in use is not the best of the last pass (reach 150, covers 20, damp 150 came first), but so few runs now burn 30 m2 or more that the order is mostly chance, and it was left alone. The British, Chicago and Thomas records set nothing, but earlier versions had been compared with them, so they are not blind. Middle run of each size, as a percentage of what the record gives for the same area (3,000 runs of `any_building`, seeds 1 to 3,000):

| Burnt, m2 | Runs | London (fitted): flow, water, time | Flow: Britain, Chicago | Time to hold: Chicago, Thomas |
|---|---|---|---|---|
| 10 to 29 | 268 | 167, 123, 72 | 196, 123 | 13, 8 |
| 30 to 99 | 290 | 111, 113, 101 | 103, 60 | 26, 16 |
| 100 to 299 | 134 | 95, 100, 109 | 77, 42 | 28, 19 |
| 300 to 999 | 28 | 80, 81, 106 | 51, 26 | 26, 18 |

- London's flow is all the water over all the time it was at work. The other flows are set beside the model's average up to the moment the fire is held.
- **Held** here means that what burns has fallen to a tenth of the most that burnt since the first water. Note 803 does not define its control time, nor say whether the clock starts at ignition, arrival or first water. Ours starts at first water, so part of this miss may be only that. The Thomas record is for fires over 200 m2.

How big the fires get is set beside England's own records, one fire at a time (3,000 runs):

| Burnt, m2 | England, in 1,000 | Model, in 1,000 |
|---|---|---|
| up to 5 | 750 | 712 |
| 6 to 10 | 82 | 53 |
| 11 to 20 | 54 | 52 |
| 21 to 50 | 44 | 72 |
| 51 to 100 | 25 | 55 |
| 101 to 200 | 16 | 31 |
| 201 to 500 | 13 | 16 |
| 501 to 1,000 | 7 | 5 |
| over 1,000 | 8 | 0 |

**Much of that agreement is put in, not foretold.** England publishes every fire since 2010 in buildings that were not homes. Leaving out sheds and garages, the years beginning in an odd number hold 99,308 (`records/england-odd.csv`, made by `records/england.py`). From those come: how soon a fire is found; the 59 in 100 that never leave the first thing alight and what it burns; the 21 in 100 that leave it but not the room and what they burn; and the choice, from three tries, of how long a door or wall holds. The model works out the rest: how the other 20 in 100 grow, and what the crews then do. The even years have not been looked at, and are kept for a final score. They will show whether these counts hold in other years, not whether the model foretells them.

| | Record | Model |
|---|---|---|
| Burnt when found, average | 3.2 m2 (London) | 7 |
| Burnt when the brigade came, average | 10.0 m2 (London) | 17 |
| Burnt at the end, average | 24.0 m2 (London); 22.1 (England 2024/25, without fires over 1,000 m2) | 22 |
| Stayed in the same class of size after the brigade came | 95 in 100 (England) | not yet counted the same way |
| Did not grow after the brigade arrived | about three quarters (London) | 91 in 100 |
| First water to spread stopped | half within 2 min, average 7.4 (London) | average 0.4 |
| Spread stopped to flames out | half within 1 min, average 13.3 (London) | average 0.7 |
| Flames out to fire dead | half within about 4 min, average 40.3 (London) | average 3.5 |

London is the 307 fires of Lund report 7003, table 4 and figure 46 (the halves are read off the graph). A few very long fires make London's averages: 90 in 100 stopped spreading within about 17 min.

**The largest miss now** is time at the scene: ours are out too soon, and the few very long and very large fires are missing: England has 8 in 1,000 over 1,000 m2 and ours 1 run in 3,000.

Crews go in behind a hose at 50 to 350 mm a second. That hardly matters at any speed a hose has been timed at.

- The smoke layer has not been tested above about 1,000 m2, so the factory hall (2,000 m2) is outside what keel-fire has been checked for, and its greatest heat, about 1,450 MW, looks too high to trust.

The factory fire: 409 of 500 runs lost nine tenths of the building or more, because nobody sees it for 25 to 70 minutes. With the earlier, simpler fire, which could not flash over, the middle run burnt 249 m2.

The energy fit planned for the electric truck fails: three calls cannot tell pumping from standing, it puts 104 kW on a truck standing still, and it is 150% out on the two battery-only calls it can be scored on. The report does not say how much water was pumped.

5,000 runs of the factory fire took 12.9 s on four cores, once the buildings were worked out (about a minute, once for all scenarios). A million would take about 45 minutes.

**Not here:** floors above, wind, neighbours, crews tiring or being hurt, crews moving. Weather is not a figure yet. Jets reach 34 to 53 m (Akron), more than half way across any building here, so reach is not limited; walls and goods in the way are not counted.

The list of what to mend, in order: https://claude.ai/artifact/M2LGim3Rw18v5wUghoxqeL

## Sources

- London: Sardqvist, *Real fire data: fires in non-residential premises in London 1994-1997*, Lund report 7003. https://lup.lub.lu.se/search/files/41506166/Report_7003_digital.pdf
- Britain 1970: Fire Research Report 5, 1974. https://nfcc.org.uk/wp-content/uploads/2023/10/Fire-research-report-5_1974-The-Use-of-Water-in-the-Extinction-of-Large-Fires-.pdf (the logarithms are taken to be natural: the report does not say)
- Chicago (Labes 1968) and Thomas 1959: Baldwin, Fire Research Note 803, 1970. https://publications.iafss.org/publications/frn/803/-1/view/frn_803.pdf
- Hose losses: Scheffey, Forssell and Benfer, Fire Protection Research Foundation, 2012, table 9, from `research/keel-twin/emergency/working-figures.csv`.
- Fires that stayed small: Fire Research Note 694. https://publications.iafss.org/publications/frn/694/-1/view/frn_694.pdf
- Hose going in: NIST Technical Note 1797, figure 70 and section 8.7. https://nvlpubs.nist.gov/nistpubs/TechnicalNotes/NIST.TN.1797.pdf . Cooling 15 m ahead: NIPV, *When water goes up in smoke*. https://nipv.nl/documenten/when-water-goes-up-in-smoke
- Fires that stay small, area burnt, England 2024/25: https://www.gov.uk/government/statistics/detailed-analysis-of-fires-england-april-2024-to-march-2025 . Read through a web extract
- Premises' floor area: Non-Domestic Building Stock in England and Wales, March 2023. https://assets.publishing.service.gov.uk/media/65c3b42a3f634b000d42c67b/non-domestic-building-stock-part-1-stock-description.pdf . Read through a web extract
- Rooms in offices: NBS Building Science Series 85, 1976, appendix. https://nvlpubs.nist.gov/nistpubs/Legacy/BSS/nbsbuildingscience85.pdf
- England, fire by fire: *Other building fires dataset*, July 2026. https://www.gov.uk/government/statistical-data-sets/fire-statistics-incident-level-datasets
- Fuel: CIB W14, 1986, in BRE's BD 2887, table 9. https://assets.publishing.service.gov.uk/media/5c7e3e0540f0b603da952aae/WS_1_DCLG_BD_2887__D23V2__286855_Final_Work_Stream_1_report.pdf
- Response: Fire Rescue Victoria, October to December 2025. https://www.frv.vic.gov.au/sites/default/files/2026-06/Structure-Fire-Response-Times-Q2-2025-26.pdf
- Crew times: NIST Technical Note 1661, figures 30 to 33, read on the page. https://nvlpubs.nist.gov/nistpubs/Legacy/TN/nbstechnicalnote1661.pdf
- Electric truck: Berliner Feuerwehr, *Abschlussbericht eLHF*, tables 8 to 18.
- The design rules' growth times and heat per square metre, and Heskestad's flame height, are from general knowledge of EN 1991-1-2 and have not been checked on the page.

Every other source was read through a web reader's extract: check a figure on its page before publishing it.
