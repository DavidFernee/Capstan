# Keel fire against real fires

`programs/real_fires.cap` puts the recorded weather, dryness and fuel of each fire into the model and sets the distance it gives beside the distance the fire ran. No constant was fitted to these fires.

**Victoria, 18 fires, 54 timed stretches:** 54% out on average, 10 within 35%, 14 within a factor of two. Mostly too fast (30%). Stretch by stretch it is far worse: 133% on average.
**California, 4 fires, 7 stretches:** 28% out, 3 within 35%. Too few to prove much, and Australia's heath model stands in for chaparral.

The first run used the weather alone and was 72% out in Victoria. Two things in the records had been left out and were added after seeing that: the water measured in the litter at Bemm River (10.3%), and that the pastures near Mt Stapylton were grazed and 70 to 100% dead. We used 85%, and took Bellfield's pastures, burnt the same day, to be the same: ASSUMED. That made it 61%.

Then new fires were made to build up speed, as published (Van Wagner 1985; nine tenths of full speed after half an hour), because these records showed they should. That made Victoria 54% and California slightly worse, 25% to 28%. The program prints all three results for Victoria.

## Why it can't follow the weather exactly

- **The same weather gives different fires.** Near Mt Stapylton a fire ran at about 1.0 km/h for two hours and then at 7.6, in the same 44 km/h wind. The wind had turned, and the long side of the fire became its front. Two runs at Tahara in the same weather went 9.7 and 4.5 km/h.
- **The published models are this far off too.** CSIRO tested the forest model used here on 71 wildfires and was out by about 80% on average (Cruz and others 2022).
- **New fires are slow.** In all eight fires whose forest or mixed run is recorded from early on (Bemm River, Deans Marsh, Kilmore, Mt Stapylton, Bellfield, Staffordshire Reef, Bayindeen, Dereel) the first stretch was slower than the model, by 1.5 to over 10 times. Building up speed over half an hour, now in the model, mends only part of it.
- **Late grass runs in 2024 were much slower** than the grass model, most likely because of roads, grazed ground and crews. We have no record that says how much each did.
- **The fastest hours are missed.** Kilmore's 9.2 km/h, Murrindindi's 12 and Bayindeen's 5.3 came with embers starting fires far ahead. The figures here are the front alone.

Flat ground is assumed throughout, and our standard forest, long grass or heath except where a fuel load was recorded. A drought factor of 8 stands for the 7 to 9 reported in 2024; 10 is ASSUMED for the others but Bemm River (7, recorded). The grass runs' hours of day are ASSUMED and make no difference.

## The records

| Fire | Speed and weather from |
|---|---|
| Cressy and Streatham 1977 | Sullivan 2004, *Nature of Severe Fire Events*. https://victoriasforestryheritage.org.au/pinefire/Sullivan_2004_NatureOfSevereFireEvents.pdf |
| Glengower to Creswick 1977 | https://victoriasforestryheritage.org.au/activities1/fire/529-glengower-creswick-fire-1977.html ; temperature and humidity from Sullivan |
| Deans Marsh to Lorne 1983 | https://victoriasforestsbushfireheritage.com/2022/07/17/ash-wednesday-1983-otways/ . Wind is the middle of 60 to 90 km/h. The page also gives "up to 22 km/h" in grass, which its own times don't bear out |
| Bemm River 1988 | Report 28, Victoria's Department of Conservation. https://www.ffm.vic.gov.au/__data/assets/pdf_file/0014/21137/report-28-fire-behaviour-fuel-reduction-burning-bemm-river-wildfire-october-1988.pdf |
| Kilmore East 2009 | Cruz and others 2012, see README |
| Murrindindi, Churchill 2009 | Fastest hour: Tolhurst's report to the Royal Commission, https://exposed.net.au/tolhurst_2009.pdf . Weather: https://vnpa.org.au/wp-content/uploads/2017/02/Victorian-2009-February-Fires.pdf |
| Eight grass runs, 2021 to 2023 | Cruz and others 2024. https://publish.csiro.au/WF/fulltext/WF24095 |
| Five fires, February 2024 | Report 107, *Major fires across Western Victoria*. Its winds are that morning's forecast, not readings. https://www.ffm.vic.gov.au/__data/assets/pdf_file/0030/786180/major-fires-across-western-victoria-2023-24.pdf |
| Guejito (Witch) 2007 | NIST Technical Note 1635; the air's temperature is ASSUMED. https://nvlpubs.nist.gov/nistpubs/Legacy/TN/nbstechnicalnote1635.pdf |
| Tubbs 2017 | https://mdpi.com/2073-4433/9/12/462/htm , which also gives 19 km in 3.25 hours; weather from Santa Rosa airport's readings (Iowa Environmental Mesonet) |
| Camp 2018 | NIST Technical Note 2135: weather at Jarbo Gap, and Openshaw for the grass; its temperatures are rounded from Oroville airport and reanalysis. https://nvlpubs.nist.gov/nistpubs/TechnicalNotes/NIST.TN.2135.pdf |
| Palisades 2025 | https://www.sdstate.edu/news/2026/03/revisiting-la-fires ; weather from Santa Monica airport, which is sheltered |

## Not every fire

This is every fire for which we found both a timed run and its weather, not every fire Victoria has had. Left out:

- **Reports that are scanned pictures we could not read:** Berringa 1995, Patrol Track 1991, Heywood 1991, Heathcote 1987, Avoca 1985, Otways 1983 (the department's own study) and Bright 1982. The department's site turns away programs that download. These are the best records left.
- **Timed runs without weather on the spot:** Aberfeldy 2013 (30 km in 16 hours), Bunyip 2009.
- **Weather or damage but no timed run found:** the 1939, 1944, 1962, 1965 and 1969 fires, the rest of Ash Wednesday, the 2003, 2006-07 and 2019-20 fires, Delburn, Redesdale, Horsham, Coleraine and Beechworth 2009, and January 2026.
- **CSIRO's own list** of about 90 wildfire runs is not published; it is shared on request.
- **California:** Cedar 2003, Thomas 2017, Woolsey 2018 and Eaton 2025: only rough press figures found.
- Rock outcrops at the start of two of the 2024 fires, and stretches whose speed the report leaves blank.
