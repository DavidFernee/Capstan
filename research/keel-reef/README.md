# Keel reef

A coral reef on the outer Great Barrier Reef, the water over it, two scuba divers whose equipment works, and the liveaboard boat that
brought them. All of it is written in Capstan: no other language draws, measures or prepares anything here.

The place, near the Whitsundays, is our reading of what was asked for.

## What is here

| File | What it does | Draws |
| --- | --- | --- |
| `lib/clear_water.cap` | What sea water does to light, at 31 wavelengths from 400 to 700 nm | no |
| `lib/lagoon_sea.cap` | The swell in the lee of a reef: height, slope and flow at a place and time | no |
| `lib/corals.cap` | Corals, sponges and sea fans, grown from rules | shapes |
| `lib/reef_fish.cap` | Reef fish and how a school holds together | shapes |
| `lib/reef.cap` | The reef: its ground, some 10,000 things growing on it, and finding what a ray meets | shapes |
| `lib/under.cap` | The camera under water: haze, sunlight through the swell, bubbles, the photographer's lamps | pictures |
| `lib/dive.cap` | A diver as weights, volumes and pressures: buoyancy, breathing, air used, finning, bubbles | no |
| `lib/made.cap` | Hoses, straps, boxes and turned parts | shapes |
| `lib/scuba.cap` | Boots, jacket, cylinder, regulator, gauge, mask and fins, fitted to any shared Keel person | shapes |
| `lib/liveaboard.cap` | The boat | shapes |
| `lib/aboard.cap` | People standing on the boat: a lookout, a hand on deck, divers about to go in | no |

The divers are the shared Keel people from `research/keel-athletes`. Nothing of the body is copied or changed here: the gear is fitted to
whatever body it is given. The wetsuit is one of the shared suits, `a.suit = WETSUIT + 3` for 3 mm, in `keel-athletes/lib/suit.cap`.

## Making the pictures

`sources.sh` lists the files each program needs, and `check.sh` builds them, through C, into `build/`. Each program takes a view, how many samples a pixel, how wide, and which band of how many:

    reef_view 0 32 1200 0 4        the reef, quarter 1 of 4
    diver_view 0 32 1200 0 4       two divers over the reef; 1 to 3 are one diver nearer; 4 to 7 the same with little round them
    boat_view 0 32 1200 0 4        the boat's bow; 1 the dive deck, 2 from the air, 3 the hulls from below

Fewer than 8 samples puts the diver's gear on a plain stand-in body, which takes seconds where a whole person takes minutes. Two whole people take
3 to 4 GB in each process, so run only two or three bands at once on a small machine.

## Checks

`research/keel-reef/check.sh` builds every program, and runs `water_checks` and `dive_checks`. They hold the work against published figures:

- Pure water's absorption: Pope and Fry 1997 (https://omlc.org/spectra/water/data/pope97.txt).
- Reef water: medians for Pacific reefs, Heron and Lizard Islands among them (https://www.mdpi.com/2072-4292/11/15/1757).
- Air used, 17.6 litres a minute at the surface: 959 dives (https://www.dhmjournal.com/images/IndividArticles/44June/Buzzacott_dhm.44.2.74-78.pdf).
- Speed for kicks a minute and their size: https://apps.dtic.mil/sti/pdfs/ADA289090.pdf (public; the scan is poor).
- The usual 11.1 litre aluminium cylinder: its maker's published size, weight, and buoyancy full and nearly empty.
- How much a suit is squashed with depth: https://www.mdpi.com/2073-4360/17/21/2820.
- Coral cover and the largest corals: https://www.aims.gov.au/reef-monitoring/whitsundays-sector-2021 and
  https://pmc.ncbi.nlm.nih.gov/articles/PMC8376919/.
- The boat's size: https://mikeball.com/vessel. The flag, lookout and equipment: Queensland's 2024 recreational diving code.

These were read through a tool that summarises pages. Read the source before relying on a figure for anything else.

## What is ours, and what is not right yet

- The reef is invented, not a survey of a real one. The boat is nobody's boat, and nothing carries a maker's or an operator's name.
- Corals and sand have colours chosen by eye. Only one published spectrum could be read, and only its blue and green half: a Montipora at Heron
  Reef gives back 13 per cent at 450 nm and 17 per cent at 540 nm. Our tan branching coral gives back 10 and 25: a little greener, and in the same
  range. The rest of that library, 105 kinds, is at https://doi.pangaea.de/10.1594/PANGAEA.804589 (Roelfsema and Phinn 2012, CC BY 3.0).
- How bright open water glows, and how much scattered light still helps make the picture, are chosen so that the picture looks right.
- Breaths a minute, bubble sizes and the boat's draught are reasonable figures, not sourced ones.
- Pictures are stills. The diver's physics runs in time, but nobody has been filmed.
- This is for pictures. Do not plan a dive with it.
- `research/keel-beach` has a second model of sea water and of the sea, for looking in from above. This one also needs light that has gone
  down and then across, and the glow by direction, seen from below. The two should become one.
