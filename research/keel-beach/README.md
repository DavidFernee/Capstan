# Keel beach: Whitehaven Beach, and the color of water

![Hill Inlet at low water](images/hill-inlet.jpg)

**Status:** experimental prototype. Whitehaven Beach and Hill Inlet, Whitsunday Island, Queensland: 12 km by 12 km, drawn by Capstan on the processor. Not for navigation.

Nobody chose the turquoise. Water takes red light within a metre or two and green within ten, clean quartz sand sends back what is left, and the real depth at each place does the rest. Another beach needs only another map, and another water if it is less clear.

| ![On the beach](images/on-the-beach.jpg) | ![Ankle deep](images/ankle-deep.jpg) | ![From the air](images/from-the-air.jpg) |
|---|---|---|
| On the beach | Ankle deep | From the air, looking south over Hill Inlet |

## Swimmers

![Two swimmers off the beach](images/swimmers.jpg)

![The same two from above](images/swimmers-from-above.jpg)

*Both swimmers are invented.* Their bodies, stroke, stinger suits and the water they stir are [Keel swimming's](https://github.com/DavidFernee/Capstan/pull/1415), swimming in this library's sea. `swimmer.sh FOLDER` writes each of them to a file, in about five minutes, because a person and this beach together are more than the compiler takes in one program. `lib/company.cap` reads the files back, and the photograph does the rest: the part of a body under water is seen bent and tinted, its shadow falls on the sand, and the waves carry its wake. Then run `photo 5` or `photo 6` in that folder, with a real copy of the map there: files that are links are refused.

## Libraries

| Library | What it does | Draws |
|---|---|---|
| `lib/optics.cap` | Water's color from what is in it and how deep it is, by wavelength and as red, green and blue. Whitehaven, clear reef and muddy inlet water | nothing |
| `lib/sea.cap` | One sea for the eye, for swimmers and for divers: `at`, `flow` and `depth` | nothing |
| `lib/place.cap` | A real piece of coast: height, depth and color | nothing |
| `lib/company.cap` | Swimmers from their files: what a line of sight meets, and the water they stir | nothing |
| `lib/photo.cap` | The photograph: refraction to the real sea floor, the net of light on the sand, sky, sun and forest | pictures |

```java
BeachSea sea = beach_sea(place, 260, 300);     // waves 260 mm high, the tide 300 mm above its middle
int up = sea.at(x, z, ms);                     // 1/32 mm, x east, y up, z south
sea.flow(x, y, z, ms);                         // sea.u sea.v sea.w, 1/32 mm a second
int deep = sea.depth(x, z);
```

`check.sh` builds and runs the checks. For a picture, run `photo VIEW WIDTH SAMPLES PART PARTS` in a folder that holds `places/whitehaven.place`, once for each part, then join them with `tools/join.py`. `PHOTO` in `sources.sh` lists what it is made of, and `check.sh` builds it.

## What is measured, and what the model says

| | Measured | Model |
|---|---|---|
| Dry sand sends back, red, green, blue | 0.59, 0.55, 0.50 (Sentinel-2, middle of the beach's cells) | used as it is |
| Green fades with depth, against red | 0.31 to 0.33 | 0.28 |
| Blue fades with depth, against red | 0.24 to 0.27 | 0.25 |
| Deep water sends back, blue, green, red | about 0.041, 0.021, 0.002 | 0.033, 0.023, 0.003 |
| Brown stain at 440 nm, for each metre | 0.045, middle of Pacific reefs | 0.049, fitted |
| Particles' backscatter at 532 nm, for each metre | 0.008, middle of Pacific reefs | 0.0123, fitted |

Two numbers, the stain and the particles, were fitted to the fading and to deep water's green. The blue of deep water was not used, and is a fifth too low; the satellite picture's own correction for haze is least sure there.

## What is assumed or wrong

- **Depth** is worked out from the water's color, not sounded. Pictures from four days differ by 0.4 m. Past about 9 m it is rough, and dark weed, mud or shade passes for deep water. The level the depths are measured from is the middle of four unknown tides, so it could be a metre out.
- **The beach's own slope** is assumed: 6 in 100, to about 3 m high. No survey was found, nor the size of the grains.
- **Waves** are assumed: 0.26 m high, up to 3.9 s apart. So is the tidal current, 0.15 m/s at most. Waves do not bend round points, pile up water or run up the sand.
- **Trees** have the satellite's color and height, but their crowns are invented and no kind of tree is told from another. Close to, they look wrong.
- **Swimmers**: skin and cloth are lit by a simpler rule than Keel people's own camera uses, and how much they shine when wet is by eye. Color is kept at the corners of a mesh made for some metres off, so they will not stand a close-up. How white water breaks into threads is drawn, not worked out. `swimmer.sh` needs a tree that also holds Keel swimming.
- **Below the surface** there is only sand: no weed, coral or fish.
- The light the plants absorb (`WATER_PLANTS`) was carried from memory of Prieur and Sathyendranath, 1981, and not checked at the page.
- The pictures were compared with satellite pictures. They were not yet compared with photographs from the ground.

## Sources

- Contains modified Copernicus Sentinel data 2023 to 2025, from the [Sentinel-2 store on Amazon S3](https://registry.opendata.aws/sentinel-2-l2a-cogs/).
- Copernicus DEM GLO-30: © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA; all rights reserved.
- Water: [Pope and Fry 1997](https://omlc.org/spectra/water/data/pope97.txt), [Smith and Baker 1981](https://frouingroup.ucsd.edu/Aw_Chl/REFRENCES/Smith-Baker-1981.pdf), [Pacific reefs](https://www.mdpi.com/2072-4292/11/15/1757), [Lee and others 1999](https://misclab.umeoce.maine.edu/ftp/classes/OO2015/Readings/Lee_HS_shallow_waters2_AO1999.pdf).
- [Tongue Bay, 2020](https://researchonline.jcu.edu.au/81043/), just north: chlorophyll 0.25 to 0.53 micrograms a litre, and one could mostly see 3 to 6.5 m down. The model's water is clearer than that, as fits still winter days on the open side.
- [Tides at Hamilton Island](https://www.msq.qld.gov.au/_/media/tmronline/msqinternet/msqfiles/home/tides/tidal-planes/2026-semidiurnal-tidal-planes.pdf): about 3.1 m between high and low water at springs.
