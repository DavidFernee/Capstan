# Keel racing: a Melbourne Cup at Flemington

Twenty-four horses run 3,200 metres at Flemington, twice past the stands. The race is worked out by a Capstan program from what is known about how horses spend their
breath; a page draws it. **Every horse, jockey, owner and set of silks is invented**, and there is no club's or sponsor's mark on anything.

![Into the straight](images/straight.jpg)

| Part | Where | What |
|---|---|---|
| The race | `lib/race.cap` | speed, breath and store for every horse, shelter behind others, room on the track, and each jockey's plan |
| Horses | `lib/stable.cap` | three thoroughbreds in racing tack, from `keel-twin`'s horse, at 24 moments of a racing gallop |
| Jockeys | `lib/perch.cap` | 24 different people from the shared Keel people (`keel-athletes`), sat in the irons with a rein in each hand |
| Flemington | `lib/flemington.cap`, `lib/grounds.cap` | Hill Stand, Grandstand, Club Stand, lawns, roses, winning post, barrier, and where some 23,700 people are |
| What is set about | `lib/fittings.cap` | cars, an ambulance, umbrellas over tables, kiosks, street lamps and a train, each made once and stood in many places |
| The page | `web/` | `index.html`, `cup.js`, `shaders.js`; the Python there packs what the programs print |

`check.sh` builds it all and holds the race and the riding to published figures (under a minute). `page.sh MAPS CROWD OUT` makes the page (about an hour).

## The race beside real ones

The sums are those of Mercier and Aftalion ([PLOS ONE 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7710124/)), who timed racehorses every tenth of a second; what
running tucked in is worth is from Spence and others ([Biology Letters 2012](https://pmc.ncbi.nlm.nih.gov/articles/PMC3391435/)). Averages of six race days:

| | Ours | 2017 Cup |
|---|---|---|
| First 800 m | 49.04 s | 48.86 s |
| Middle 1,400 m | 92.37 s | 92.91 s |
| Last 1,000 m | 60.20 s | 59.42 s |
| Last 600 m | 35.68 s | 35.63 s |
| Last 400 m | 23.58 s | 24.05 s |
| Last 200 m | 11.85 s | 12.20 s |
| All of it | 3:21.62 | 3:21.19 |

Sections of 2017 are from anzbloodstocknews.com. **The numbers that make horses differ, and how jockeys judge pace, were set so that a field runs these sections.** So the
table shows that the sums can run a real Cup, not that they foretell one. No horse is ever where another is, and the fastest moment (19.2 m/s) is under the record over
two furlongs (43.71 mph, [Guinness World Records](https://guinnessworldrecords.com/world-records/fastest-speed-for-a-race-horse)).

## Flemington

The track, its rails, roads, river, trees, buildings and the city are cut by `web/site.py` from Overture's open maps, which hold OpenStreetMap's (© OpenStreetMap
contributors, ODbL). The lap comes out at 2,313 m; the Hong Kong Jockey Club's guide gives 2,312 m, with a 450 m straight and 30 m of width.

![Past the Club Stand the first time](images/stands.jpg)

The shapes of the stands follow what their makers have published: the Club Stand of 2018, five levels with white concrete petals and a garden; the Grandstand of 2000, five
seating levels behind glass under a sloping glass roof; the Hill Stand, one banked tier. **Supposed:** every height, the depth of each floor, where the tents, flags,
screens and barrier stand, the colours, and the trees behind the lawn.

Of the surroundings the map gives where the houses, towers, streets, river and 3,682 of the trees are. **Supposed** are the shapes of roofs, windows, verandahs and
gardens, what kind each tree is, the trees along streets and the river, every parked car, lamp and umbrella, and the train behind the stands. What is seen through a window
is worked out by the shader and is nobody's room. The ground runs as the camera pans, as in the Light Horse pictures of `keel-1917`: open for a 110th of a second.

## Horses and riders

Horses are `keel-twin`'s, longer in the stride: 6.9 to 7.0 m at racing pace. Jockeys crouch off the saddle with a flat back, which Pfau and others
found lets a horse go faster (Science 325 (2009) 289), and push along with the neck in the last few hundred metres. Heights and weights are spread as
licensed jockeys' are (156 to 168 cm, 50 to 55 kg). Silks, breeches, boots and caps are made in `web/riders.py` from each body's own skin and kit, let out and smoothed.

## How a jockey moves

A jockey is not still. The hips rise and fall with the horse, a little less and a little later, and go to and fro against it; the back rocks, which holds the head steadier
than the hips; the legs fold and open over the irons; the arms go with the horse's neck, and push along it in a finish. `programs/perch_checks.cap` measures all 24:

| Over one stride at racing pace | Ours | Published on real horses |
|---|---|---|
| Hips, up and down | 81 mm | 86 mm riding out ([Walker and others 2016](https://rvc-repository.worktribe.com/output/1395675)), 85 mm galloping ([Horan and others](https://pmc.ncbi.nlm.nih.gov/articles/PMC8610270/)) |
| Hips, to and fro | 49 mm | 61 mm and 33 mm, the same two |
| Head, up and down | 63 mm | 60 mm, 50 to 90, in races ([PMC12033360](https://pmc.ncbi.nlm.nih.gov/articles/PMC12033360/)) |
| Head, riding hard | 97 mm | none found for a finish |
| Hips with the horse, up and down | in step, 24 of 24 | in step, a little late |
| Hips with the horse, to and fro | opposite, 24 of 24 | opposite |

**Supposed:** how late each part goes, how far the hands push in a finish (about 250 mm to and fro), and how all of it changes from sitting still to riding hard.

## What is wrong or missing

- A stride's length stays the same at every racing speed, so a slower horse takes slower strides. Real ones shorten too. Feet do not slip on the ground.
- There are three builds of horse in five kinds of coat, not twenty-four different horses. White marks differ from horse to horse, but where a blaze or a sock ends goes with the build.
- Every jockey sits the same way, though no two backs rock as far. They ride with hands and body alone: no whip, no looking round, no sway from side to side.
- Silks do not fall as cloth does; they shake by a formula. Cloth from `keel-cloth` would be the next step.
- No sound. No falls, no protests, no late scratchings. The barrier has no front gates that swing, and is not towed away: it goes out of sight after a minute.
- People in the crowd are two dozen, met again and again in other clothes, and from far off they are pictures turned to face whoever looks.
- Not looked at beside real footage, frame by frame. How it runs on a telephone has not been tested.
