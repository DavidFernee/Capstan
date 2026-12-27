# Keel scenario

**Status:** experimental prototype. **A simulation, for games and learning. Not for real fire decisions, firefighting, planning or safety.**

A fire scenario as a table of figures, run many times over with values drawn from a seed. All of it Capstan, in whole numbers, so the same seed gives the same run on every machine. The first scenario is a fire in a joinery works that does not exist.

```
research/keel-scenario/check.sh          # after `make native`; about a minute
```

| File | What it has |
|---|---|
| `scenarios/*.csv` | A scenario: 44 figures, each with a low, a likely and a high value, its kind (published, guess, fitted, invented) and source |
| `lib/scenario` | Reads a table and draws one run's values from a seed |
| `lib/premises` | The building on fire, from keel-fire's rooms, smoke and flashover (`research/keel-fire/lib/quick`) |
| `lib/records` | What published records of real fires say |
| `programs/fit_london` | How the three fitted figures were set |
| `lib/callout` | One run: found, trucks sent, tanks, hydrants, a dam, the electric truck's battery and diesel |
| `programs/many_runs` | Many runs, their spread, and which figures matter most |
| `programs/records` | The model beside published records of real fires |
| `programs/berlin` | The electric truck's energy beside eleven recorded calls |

## How far off it is

It is **not accurate yet**. Three figures were set by London's records alone: `reach` (the share of water that boils on what burns), `damp` (water on each burnt square metre once the flames are out) and `covers` (how much fire a crew gives one jet). `programs/fit_london` tries 48 mixes, and several score nearly alike. The one in use was best over 400 runs and second over 500; it was left alone. The British, Chicago and Thomas records set nothing, but earlier versions had been compared with them, so they are not blind. Middle run of each size, as a percentage of what the record gives for the same area (3,000 runs of `any_building`, seeds 1 to 3,000):

| Burnt, m2 | Runs | London (fitted): flow, water, time | Flow: Britain, Chicago | Time to hold: Chicago, Thomas |
|---|---|---|---|---|
| 10 to 29 | 322 | 195, 128, 66 | 206, 131 | 14, 8 |
| 30 to 99 | 377 | 118, 111, 92 | 108, 63 | 23, 15 |
| 100 to 299 | 644 | 93, 97, 106 | 79, 42 | 25, 17 |
| 300 to 999 | 1,057 | 80, 83, 106 | 57, 29 | 23, 17 |
| 1,000 to 3,000 | 83 | 65, 71, 123 | 38, 18 | 25, 19 |

- London's flow is all the water over all the time it was at work. The other flows are set beside the model's average up to the moment the fire is held.
- **Held** here means that what burns has fallen to a tenth of the most that burnt since the first water. Note 803 does not define its control time, nor say whether the clock starts at ignition, arrival or first water. Ours starts at first water, so part of this miss may be only that. The Thomas record is for fires over 200 m2.

How the fires went is a clearer test. 3,000 runs, all sizes together, so a different mix of fires from the real ones:

| | Record | Model |
|---|---|---|
| Never left the first room, in 100 | 58 | 61 |
| Did not grow after discovery | about half | 35 in 100 |
| Did not grow after the brigade arrived | about three quarters | 63 in 100 |
| First water to spread stopped, average | 7.4 min | 2.6 |
| Spread stopped to flames out, average | 13.3 min | 5.2 |
| Flames out to fire dead, average | 40.3 min | 23.8 |

The first row is Britain, 1963, single-storey non-residential buildings (Note 694, table 6A, read through a web extract; it gives 55 to 62 by time of attendance). The share that never left the first thing alight, 21 in 100, is from the same table and is put in, not tested. The rest is London. None of these set anything. "Did not grow" is our choice of under a tenth. London's averages are pulled up by a few very long fires (first water to spread stopped: average 7.4 min, but standard deviation 25), so its ordinary fire is likely nearer ours than the table looks. Its graphs would show that; we have not been able to read them. Crews go in behind a hose at 50 to 350 mm a second. That hardly matters: only at 5 to 20 mm a second, far slower than any hose was timed at, would the spread take as long to stop as London's average, so we did not set it to fit. Fire goes from room to room when a wall or door gives way, after 5 to 60 minutes: a guess.

- The smoke layer has not been tested above about 1,000 m2, so the factory hall (2,000 m2) is outside what keel-fire has been checked for, and its greatest heat, about 1,450 MW, looks too high to trust.

The factory fire: 424 of 500 runs lost nine tenths of the building or more, because nobody sees it for 25 to 70 minutes. With the earlier, simpler fire, which could not flash over, the middle run burnt 249 m2.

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
- Fuel: CIB W14, 1986, in BRE's BD 2887, table 9. https://assets.publishing.service.gov.uk/media/5c7e3e0540f0b603da952aae/WS_1_DCLG_BD_2887__D23V2__286855_Final_Work_Stream_1_report.pdf
- Response: Fire Rescue Victoria, October to December 2025. https://www.frv.vic.gov.au/sites/default/files/2026-06/Structure-Fire-Response-Times-Q2-2025-26.pdf
- Crew times: NIST Technical Note 1661, figures 30 to 33, read on the page. https://nvlpubs.nist.gov/nistpubs/Legacy/TN/nbstechnicalnote1661.pdf
- Electric truck: Berliner Feuerwehr, *Abschlussbericht eLHF*, tables 8 to 18.
- The design rules' growth times and heat per square metre, and Heskestad's flame height, are from general knowledge of EN 1991-1-2 and have not been checked on the page.

Every other source was read through a web reader's extract: check a figure on its page before publishing it.
