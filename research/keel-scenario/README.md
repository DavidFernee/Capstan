# Keel scenario

**Status:** experimental prototype. **A simulation, for games and learning. Not for real fire decisions, firefighting, planning or safety.**

A fire scenario as a table of figures, run many times over with values drawn from a seed. All of it Capstan, in whole numbers, so the same seed gives the same run on every machine. The first scenario is a fire in a joinery works that does not exist.

```
research/keel-scenario/check.sh          # after `make native`; about half a minute
```

| File | What it has |
|---|---|
| `scenarios/*.csv` | A scenario: 34 figures, each with a low, a likely and a high value, its kind (published, guess, invented) and source |
| `lib/scenario` | Reads a table and draws one run's values from a seed |
| `lib/hall` | A fire on the floor of one hall and the water that lands on it. A stand-in for keel-fire's fire in rooms |
| `lib/callout` | One run: found, trucks sent, tanks, hydrants, a dam, the electric truck's battery and diesel |
| `programs/many_runs` | Many runs, their spread, and which figures matter most |
| `programs/records` | The model beside published records of real fires |
| `programs/berlin` | The electric truck's energy beside eleven recorded calls |

## How far off it is

It is **not accurate yet**. Nothing was adjusted to fit the records below. Middle run of each size, as a percentage of what the record gives for the same area (4,000 runs of `any_building`, seeds 1 to 4,000):

| Burnt, m2 | Runs | Flow: London, Britain, Chicago | Water: London | Time to hold: London, Chicago, Thomas |
|---|---|---|---|---|
| 10 to 29 | 867 | 182, 180, 113 | 45 | 16, 16, 10 |
| 30 to 99 | 1,954 | 100, 96, 56 | 41 | 30, 29, 18 |
| 100 to 299 | 964 | 66, 61, 34 | 37 | 36, 34, 23 |
| 300 to 999 | 156 | 44, 40, 21 | 33 | 45, 40, 29 |

London's time is how long water was applied, not when the fire was held, so that column is only a rough guide. The energy fit planned for the electric truck fails: three calls cannot tell pumping from standing, it puts 104 kW on a truck standing still, and it is 150% out on the two battery-only calls it can be scored on. The report does not say how much water was pumped.

20,000 runs of the factory fire took 25 s on four cores: about 21 minutes for a million.

**Not here:** smoke, air, flashover, the roof failing, wind, whether a jet reaches, hose losses, crews tiring or being hurt, damping down after the flames are out. Weather is not a figure yet.

The list of what to mend, in order: https://claude.ai/artifact/M2LGim3Rw18v5wUghoxqeL

## Sources

- London: Sardqvist, *Real fire data: fires in non-residential premises in London 1994-1997*, Lund report 7003. https://lup.lub.lu.se/search/files/41506166/Report_7003_digital.pdf
- Britain 1970: Fire Research Report 5, 1974. https://nfcc.org.uk/wp-content/uploads/2023/10/Fire-research-report-5_1974-The-Use-of-Water-in-the-Extinction-of-Large-Fires-.pdf (the logarithms are taken to be natural: the report does not say)
- Chicago (Labes 1968) and Thomas 1959: Baldwin, Fire Research Note 803, 1970. https://publications.iafss.org/publications/frn/803/-1/view/frn_803.pdf
- 60 L/m2: Sardqvist's Lund thesis. https://core.ac.uk/download/83773856.pdf
- Fuel: CIB W14, 1986, in BRE's BD 2887, table 9. https://assets.publishing.service.gov.uk/media/5c7e3e0540f0b603da952aae/WS_1_DCLG_BD_2887__D23V2__286855_Final_Work_Stream_1_report.pdf
- Response: Fire Rescue Victoria, October to December 2025. https://www.frv.vic.gov.au/sites/default/files/2026-06/Structure-Fire-Response-Times-Q2-2025-26.pdf
- Electric truck: Berliner Feuerwehr, *Abschlussbericht eLHF*, tables 8 to 18.
- The design rules' growth times and heat per square metre, and Heskestad's flame height, are from general knowledge of EN 1991-1-2 and have not been checked on the page.

Every other source was read through a web reader's extract: check a figure on its page before publishing it.
