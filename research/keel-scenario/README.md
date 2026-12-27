# Keel scenario

**Status:** experimental prototype. **A simulation, for games and learning. Not for real fire decisions, firefighting, planning or safety.**

A fire scenario as a table of figures, run many times over with values drawn from a seed. All of it Capstan, in whole numbers, so the same seed gives the same run on every machine. The first scenario is a fire in a joinery works that does not exist.

```
research/keel-scenario/check.sh          # after `make native`; about a minute
```

| File | What it has |
|---|---|
| `scenarios/*.csv` | A scenario: 41 figures, each with a low, a likely and a high value, its kind (published, guess, fitted, invented) and source |
| `lib/scenario` | Reads a table and draws one run's values from a seed |
| `lib/premises` | The building on fire, from keel-fire's rooms, smoke and flashover (`research/keel-fire/lib/quick`) |
| `lib/records` | What published records of real fires say |
| `programs/fit_london` | How the three fitted figures were set |
| `lib/callout` | One run: found, trucks sent, tanks, hydrants, a dam, the electric truck's battery and diesel |
| `programs/many_runs` | Many runs, their spread, and which figures matter most |
| `programs/records` | The model beside published records of real fires |
| `programs/berlin` | The electric truck's energy beside eleven recorded calls |

## How far off it is

It is **not accurate yet**. Three figures were set by London's records alone: `reach` (the share of water that boils on what burns), `damp` (water on each burnt square metre once the flames are out) and `covers` (how much fire a crew gives one jet). `programs/fit_london` tried 48 mixes in its last pass. Many scored nearly alike; the second best, 156 against 144, was taken because the best lay at the edge of what was tried. The British, Chicago and Thomas records set nothing, but earlier versions had been compared with them, so they are not blind. Middle run of each size, as a percentage of what the record gives for the same area (3,000 runs of `any_building`, seeds 1 to 3,000):

| Burnt, m2 | Runs | London (fitted): flow, water, time | Flow: Britain, Chicago | Time to hold: Chicago, Thomas |
|---|---|---|---|---|
| 10 to 29 | 251 | 173, 120, 71 | 185, 116 | 15, 9 |
| 30 to 99 | 503 | 116, 111, 93 | 109, 63 | 22, 14 |
| 100 to 299 | 881 | 92, 96, 105 | 77, 42 | 24, 17 |
| 300 to 999 | 1,279 | 80, 83, 105 | 57, 29 | 24, 17 |
| 1,000 to 3,000 | 76 | 64, 70, 122 | 41, 20 | 24, 18 |

- London's flow is all the water over all the time it was at work. The other flows are set beside the model's average up to the moment the fire is held.
- **Held** here means that what burns has fallen to a tenth of the most that burnt since the first water. Note 803 does not define its control time, nor say whether the clock starts at ignition, arrival or first water. Ours starts at first water, so part of this miss may be only that. The Thomas record is for fires over 200 m2.

London's own stages are a clearer test, and set nothing. 2,000 runs, all sizes together, so a different mix of fires from London's:

| | London | Model |
|---|---|---|
| Did not grow after discovery | about half | 32 in 100 |
| Did not grow after the brigade arrived | about three quarters | 62 in 100 |
| First water to spread stopped, average | 7.4 min | 0.9 |
| Spread stopped to flames out, average | 13.3 min | 8.5 |
| Flames out to fire dead, average | 40.3 min | 28.8 |

"Did not grow" is our choice of under a tenth. London's averages are pulled up by a few very long fires. So the plainest fault is that spread stops at once when water arrives: our fire has at most two compartments to go through, and every small fire keeps growing until trucks come, where many real ones stay with what they started on.

- The smoke layer has not been tested above about 1,000 m2, so the factory hall (2,000 m2) is outside what keel-fire has been checked for, and its greatest heat, about 1,400 MW, looks too high to trust.

The factory fire: 437 of 500 runs lost nine tenths of the building or more, because nobody sees it for 25 to 70 minutes. With the earlier, simpler fire, which could not flash over, the middle run burnt 249 m2.

The energy fit planned for the electric truck fails: three calls cannot tell pumping from standing, it puts 104 kW on a truck standing still, and it is 150% out on the two battery-only calls it can be scored on. The report does not say how much water was pumped.

5,000 runs of the factory fire took 17.7 s on four cores, of which about 4 s is working the building out once. A million would take about 45 minutes.

**Not here:** more than two compartments, wind, neighbours, crews tiring or being hurt, crews moving. Weather is not a figure yet. Jets reach 34 to 53 m (Akron), more than half way across any building here, so reach is not limited; walls and goods in the way are not counted.

The list of what to mend, in order: https://claude.ai/artifact/M2LGim3Rw18v5wUghoxqeL

## Sources

- London: Sardqvist, *Real fire data: fires in non-residential premises in London 1994-1997*, Lund report 7003. https://lup.lub.lu.se/search/files/41506166/Report_7003_digital.pdf
- Britain 1970: Fire Research Report 5, 1974. https://nfcc.org.uk/wp-content/uploads/2023/10/Fire-research-report-5_1974-The-Use-of-Water-in-the-Extinction-of-Large-Fires-.pdf (the logarithms are taken to be natural: the report does not say)
- Chicago (Labes 1968) and Thomas 1959: Baldwin, Fire Research Note 803, 1970. https://publications.iafss.org/publications/frn/803/-1/view/frn_803.pdf
- Hose losses: Scheffey, Forssell and Benfer, Fire Protection Research Foundation, 2012, table 9, from `research/keel-twin/emergency/working-figures.csv`.
- Fuel: CIB W14, 1986, in BRE's BD 2887, table 9. https://assets.publishing.service.gov.uk/media/5c7e3e0540f0b603da952aae/WS_1_DCLG_BD_2887__D23V2__286855_Final_Work_Stream_1_report.pdf
- Response: Fire Rescue Victoria, October to December 2025. https://www.frv.vic.gov.au/sites/default/files/2026-06/Structure-Fire-Response-Times-Q2-2025-26.pdf
- Crew times: NIST Technical Note 1661, figures 30 to 33, read on the page. https://nvlpubs.nist.gov/nistpubs/Legacy/TN/nbstechnicalnote1661.pdf
- Electric truck: Berliner Feuerwehr, *Abschlussbericht eLHF*, tables 8 to 18.
- The design rules' growth times and heat per square metre, and Heskestad's flame height, are from general knowledge of EN 1991-1-2 and have not been checked on the page.

Every other source was read through a web reader's extract: check a figure on its page before publishing it.
