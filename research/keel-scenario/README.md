# Keel scenario

**Status:** experimental prototype. **A simulation, for games and learning. Not for real fire decisions, firefighting, planning or safety.**

A fire scenario as a table of figures, run many times over with values drawn from a seed. All of it Capstan, in whole numbers, so the same seed gives the same run on every machine. The first scenario is a fire in a joinery works that does not exist.

```
research/keel-scenario/check.sh          # after `make native`; about four minutes, and eight more the first time
```

| File | What it has |
|---|---|
| `scenarios/*.csv` | A scenario: 55 figures, each with a low, a likely and a high value, its kind (published, guess, fitted, invented) and source |
| `scenarios/places/*.csv` | A shop, office, eating place, factory, warehouse or farm: the few figures that differ (made by `records/places.py`) |
| `scenarios/water/*.csv` | A weak main, a tanker shuttle, a dam or river, or only what the trucks bring |
| `lib/scenario` | Reads a table and draws one run's values from a seed |
| `lib/premises` | The building on fire, from keel-fire's rooms, smoke and flashover (`research/keel-fire/lib/quick`) |
| `lib/records` | What published records of real fires say |
| `programs/fit_london` | How the three fitted figures were set |
| `lib/callout` | One run: found, trucks sent, tanks, hydrants, a dam, the electric truck's battery and diesel |
| `programs/many_runs` | Many runs, their spread, and which figures matter most |
| `programs/records` | The model beside published records of real fires |
| `programs/places` | Every kind of building with every water supply |
| `programs/berlin` | The electric truck's energy beside eleven recorded calls |

## How far off it is

It is **not accurate yet**. Three figures were set by London's records alone: `reach` (the share of water that boils on what burns), `damp` (water on each burnt square metre once the flames are out) and `covers` (how much fire a crew gives one jet). `programs/fit_london` tries 48 mixes, and several score nearly alike. The one in use (reach 150, covers 35, damp 120) came first in the last pass, after some of the fire was hidden from the hoses. The British, Chicago and Thomas records set nothing, but earlier versions had been compared with them, so they are not blind. Middle run of each size, as a percentage of what the record gives for the same area (3,000 runs of `any_building`, seeds 1 to 3,000):

| Burnt, m2 | Runs | London (fitted): flow, water, time | Flow: Britain, Chicago | Time to hold: Chicago, Thomas |
|---|---|---|---|---|
| 10 to 29 | 250 | 130, 136, 128 | 141, 90 | 31, 18 |
| 30 to 99 | 196 | 110, 117, 111 | 121, 71 | 16, 10 |
| 100 to 299 | 123 | 97, 97, 105 | 86, 47 | 16, 11 |
| 300 to 999 | 44 | 87, 79, 87 | 60, 31 | 15, 11 |
| 1,000 and over | 10 | 93, 79, 101 | 60, 28 | 13, 10 |

- London's flow is all the water over all the time it was at work. The other flows are set beside the model's average up to the moment the fire is held.
- **Held** here means that what burns has fallen to a tenth of the most that burnt since the first water. Note 803 does not define its control time, nor say whether the clock starts at ignition, arrival or first water. Ours starts at first water, so part of this miss may be only that. The Thomas record is for fires over 200 m2.

How big the fires get is set beside England's own records, one fire at a time (3,000 runs):

| Burnt, m2 | England, in 1,000 | Model, in 1,000 |
|---|---|---|
| up to 5 | 750 | 734 |
| 6 to 10 | 82 | 67 |
| 11 to 20 | 54 | 53 |
| 21 to 50 | 44 | 53 |
| 51 to 100 | 25 | 32 |
| 101 to 200 | 16 | 29 |
| 201 to 500 | 13 | 18 |
| 501 to 1,000 | 7 | 7 |
| over 1,000 | 8 | 3 |

**Much of that agreement is put in, not foretold.** England publishes every fire since 2010 in buildings that were not homes. Leaving out sheds and garages, the years beginning in an odd number hold 99,308 (`records/england-odd.csv`, made by `records/england.py`). From those come: how soon a fire is found; the 59 in 100 that never leave the first thing alight and what it burns; the 21 in 100 that leave it but not the room and what they burn; and the choice, from three tries, of how long a door or wall holds. So does how many trucks are sent. The model works out the rest: how the other 20 in 100 grow, and what the crews then do. How large the buildings are comes from elsewhere: the premises of England and Wales, with bigger ones on fire more often by Rutstein's rule (floor to the power 0.5 to 1.0; 0.75 here). That is what brought the fires over 500 m2 in. The even years have not been looked at, and are kept for a final score. They will show whether these counts hold in other years, not whether the model foretells them.

| | Record | Model |
|---|---|---|
| Burnt when found, average | 3.2 m2 (London) | 9 |
| Burnt when the brigade came, average | 10.0 m2 (London) | 19 |
| Burnt at the end, average | 24.0 m2 (London); 22.1 (England 2024/25, without fires over 1,000 m2) | 27 |
| Stayed in the same class of size after the brigade came | 95 in 100 (England) | not yet counted the same way |
| Did not grow after the brigade arrived | about three quarters (London) | 85 in 100 |
| First water to spread stopped | half within 2 min, average 7.4 (London) | half at once, average 0.9 |
| Spread stopped to flames out | half within 1 min, average 13.3 (London) | half within 1 min, average 2.9 |
| Flames out to fire dead | half within about 4 min, average 40.3 (London) | half within 2.5 min, average 4.7 |
| First try had to be followed by a stronger one | 87 beside 281 fires described (London) | 31 in 100 (set to match) |

London is the 307 fires of Lund report 7003, table 4 and figure 46 (the halves are read off the graph). A few very long fires make London's averages: 90 in 100 stopped spreading within about 17 min.

The crews' side, in 100 fires of each size. Trucks were set by these; hours were not:

| Burnt, m2 | Four vehicles or more: England, model | Seven or more | Over two hours at the scene |
|---|---|---|---|
| up to 5 | 18, 26 | 2, 2 | 14, 25 |
| 21 to 50 | 62, 64 | 31, 29 | 70, 27 |
| 101 to 200 | 85, 83 | 61, 54 | 90, 39 |
| 501 to 1,000 | 96, 100 | 85, 81 | 94, 59 |

Crews now take time to get in and to find what burns, as blindfolded crews did in Lambert's trials, and afterwards they turn over what burnt and pack up. The packing up is England's: how long trucks stayed at fires that were out before anyone called.

**The largest miss now** is still time. At fires of 21 to 500 m2 our crews leave hours too early: turning over is one spread of times for every size of fire, because the one study found (25 fires in Phoenix) does not say how it grows with the floor burnt, and nobody stays to watch. Crews now go at a fire of up to about 10 m2 with one hose reel first (114 L/min, as London's), and with hoses if it still burns when a second one could be ready. That brought the smaller fires' water flow and the damping down nearer London's. In London nearly a third as many first tries failed as there were fires, and ours hardly ever did, because water always found what burnt. So in 42 in 100 fires some of what burns (10 to 60 in 100) is now hidden from every hose at first and uncovered as crews work. No published share was found: the 42 was set to give London's failures, and the rest is a guess. London's times were not used for it, and the middle ones came closer (flames out in 1 min, as there). The longest fires are still missing.

## Other places and other water

A place or a water supply is a short table laid over `any_building`: `s.change(table)`. A new one needs no code. In 1,000 fires, by floor burnt (300 runs of each, so the last column is only a few fires):

| | Up to 5 m2: England, model | 6 to 20 | 21 to 200 | Over 200 |
|---|---|---|---|---|
| shop | 800, 770 | 122, 96 | 63, 102 | 15, 29 |
| office | 839, 846 | 98, 70 | 55, 63 | 10, 20 |
| eating place | 746, 723 | 156, 153 | 87, 113 | 12, 10 |
| factory | 644, 693 | 194, 152 | 114, 129 | 47, 23 |
| warehouse | 551, 573 | 186, 106 | 159, 219 | 104, 99 |
| farm | 238, 300 | 232, 63 | 354, 278 | 175, 356 |

How soon a fire is found, how long the first truck takes, and the share that never leave the first thing or the first room, with what those burn, are put in from the same English fires (odd years). So the first column is mostly put in. How large the rest grow is worked out, from floors in the building stock, and that is where the test is. Farms and warehouses come out worst, as they do in England. In every kind too few stop between 6 and 20 m2, farms have twice too many over 200 m2, and factories half too few. No record of how large farm buildings are was found, so theirs is a guess. Runs change by a few in 100 whenever a figure is added, since the draws change.

**Water makes little difference here, and that is not yet to be believed.** With tanks alone, crews at a warehouse run short in 67 of 100 fires over 20 m2 instead of 39, and the average burnt goes from 206 to 327 m2; in a shop it hardly changes. Most of these fires are either stopped by the first tanks or lost before anybody comes. We looked for a record of losses with and without hydrants and found none with figures we could use.

Fires now grow as 2,965 fires in Swedish commercial buildings suggest, half of them slower than 336 s to 1 MW. The design rules' 150 to 600 s that stood here before are meant for safety, and made fires too large.

**Wind** blows through the openings, half facing it and half at the back, at 0 to 13 m/s (Melbourne Airport's average is 5.7). Over all fires it changes the figures above by only a few per cent. Keel-fire's detailed model was close on two of NIST's three wind-driven fires (Technical Note 1618) and gave 17 MW where the third peaked at 32, so the worst wind may be too mild here.

- The smoke layer has not been tested above about 1,000 m2, so the factory hall (2,000 m2) is outside what keel-fire has been checked for, and its greatest heat, about 1,160 MW in the middle run, looks too high to trust.

The factory fire: 326 of 500 runs lost nine tenths of the building or more, because nobody sees it for 25 to 70 minutes. With the earlier, simpler fire, which could not flash over, the middle run burnt 249 m2.

The energy fit planned for the electric truck fails: three calls cannot tell pumping from standing, it puts 104 kW on a truck standing still, and it is 150% out on the two battery-only calls it can be scored on. The report does not say how much water was pumped.

5,000 runs of the factory fire took 12.9 s on four cores, once the buildings were worked out (about a minute, once for all scenarios). A million would take about 45 minutes.

**Not here:** how watching and turning over grow with the size of a fire (looked for twice; nothing published was found), floors above, wind outside the building, rain and heat, neighbours, crews tiring or being hurt, crews moving. Jets reach 34 to 53 m (Akron), more than half way across any building here, so reach is not limited; walls and goods in the way are not counted.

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
- Wind: Bureau of Meteorology, Melbourne Airport. https://www.bom.gov.au/climate/averages/tables/cw_086282.shtml . Read through a web extract
- Rooms in shops: 168 premises, Zalok and Hadjisophocleous, *Fire Safety Science* 9, 2008. https://publications.iafss.org/publications/fss/9/63/view/fss_9-63.pdf . Read through a web extract
- Rooms in offices: NBS Building Science Series 85, 1976, appendix. https://nvlpubs.nist.gov/nistpubs/Legacy/BSS/nbsbuildingscience85.pdf
- England, fire by fire: *Other building fires dataset*, July 2026. https://www.gov.uk/government/statistical-data-sets/fire-statistics-incident-level-datasets
- Bigger buildings have more fires: Rutstein, *Fire Surveyor* 8(2), 1979, as table 3.1 of Sandberg, Lund. https://lup.lub.lu.se/luur/download?func=downloadFile&recordOId=1689301&fileOId=1974425
- Finding the fire and taking a hose in: Lambert, 2018. http://www.cfbt-be.com/images/artikelen/artikel_44_EN.pdf . Read through a web extract
- Turning over: Bolstad-Johnson and others, *AIHAJ* 61, 2000. https://aircoalition.org/dev/wp-content/uploads/2025/06/Phoenix-study-Firefighter-Exposures-During-Overhaul.pdf . Read through a web extract
- Fuel: CIB W14, 1986, in BRE's BD 2887, table 9. https://assets.publishing.service.gov.uk/media/5c7e3e0540f0b603da952aae/WS_1_DCLG_BD_2887__D23V2__286855_Final_Work_Stream_1_report.pdf
- Response: Fire Rescue Victoria, October to December 2025. https://www.frv.vic.gov.au/sites/default/files/2026-06/Structure-Fire-Response-Times-Q2-2025-26.pdf
- Crew times: NIST Technical Note 1661, figures 30 to 33, read on the page. https://nvlpubs.nist.gov/nistpubs/Legacy/TN/nbstechnicalnote1661.pdf
- Electric truck: Berliner Feuerwehr, *Abschlussbericht eLHF*, tables 8 to 18.
- How fast fires grow: Nilsson, Johansson and Van Hees, *Fire Safety Science* 11, 2014, table 5. https://publications.iafss.org/publications/fss/11/517/view/fss_11-517.pdf . Read through a web extract
- Fuel in shops and offices: EN 1991-1-2, table E.4, in a European Commission workshop paper. https://eurocodes.jrc.ec.europa.eu/sites/default/files/2022-06/03a-VASSART-EC-FireDesign-WS.pdf . Read through a web extract, which gives only the value four in five stay under
- Tanker shuttles: https://www.fireengineering.com/firefighting/water-shuttle-effectiveness-shown-in-7-department-drill/ and https://gotbigwater.com/content/front/file/PITT2601%20Drill%20Summary%20041926.pdf . Read through web extracts
- The design rules' heat per square metre, and Heskestad's flame height, are from general knowledge of EN 1991-1-2 and have not been checked on the page.

Every other source was read through a web reader's extract: check a figure on its page before publishing it.
