# Keel racing: a Melbourne Cup at Flemington

Twenty-four horses run 3,200 metres at Flemington, twice past the stands. The race is worked out by a Capstan program from what is known about how horses spend their
breath; a page draws it. **Every horse, jockey, owner and set of silks is invented**, and there is no club's or sponsor's mark on anything.

![Into the straight](images/straight.jpg)

| Part | Where | What |
|---|---|---|
| The race | `lib/race.cap` | speed, breath and store for every horse, shelter behind others, room on the track, and each jockey's plan |
| Horses | `lib/stable.cap` | three thoroughbreds in racing tack, from `keel-twin`'s horse, at 24 moments of a racing gallop |
| How they are thrown about | [`keel-twin/lib/animal/gallop.cap`](../keel-twin/lib/animal/gallop.cap) | horse and rider as two bodies, worked out from the pushes of four feet; any rider can use it |
| Jockeys | `lib/perch.cap` | 24 different people from the shared Keel people (`keel-athletes`), sat in the irons with a rein in each hand |
| Flemington | `lib/flemington.cap`, `lib/grounds.cap` | Hill Stand, Grandstand, Club Stand, lawns, rose beds (the page plants the bushes), winning post, barrier, and where some 23,700 people are |
| Racegoers | `people/` | sixteen of the shared Keel people dressed for the day, made light by `keel-people` |
| Cars, buses, ambulance, police | `roads/` | fifteen of `keel-twin`'s newest vehicles, thinned for the page to four sizes |
| What is set about | `lib/fittings.cap` | umbrellas over tables, kiosks, street lamps and a train, each made once and stood in many places |
| The page | `web/` | `index.html`, `cup.js`, `shaders.js`; the Python there packs what the programs print, and `plait.py` lays the files out so that they squeeze to half |

`check.sh` builds it all and holds the race and the riding to published figures (under a minute). `page.sh MAPS CROWD VEHICLES PEOPLE OUT` makes the page (three hours or so).

The newest vehicles and people are on branches of their own that are not merged yet, so the page is made from checkouts of those: vehicles from `claude/project-thread-drl4c9` (#1412), and
people, clothes, hats and hair from `claude/project-thread-e10wh9` (#1419, at 2353837e). Nothing of theirs is copied here. When they change, run `page.sh` again.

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
gardens, what kind each tree is, the trees along streets and the river, every car, bus, lamp and umbrella, and the train behind the stands. What is seen through a window
is worked out by the shader and is nobody's room. The ground runs as the camera pans, as in the Light Horse pictures of `keel-1917`: open for a 110th of a second.

## Horses and riders

Horses are `keel-twin`'s, longer in the stride: 6.9 to 7.0 m at racing pace. Jockeys crouch off the saddle with a flat back, which Pfau and others
found lets a horse go faster (Science 325 (2009) 289), and push along with the neck in the last few hundred metres. Heights and weights are spread as
licensed jockeys' are (156 to 168 cm, 50 to 55 kg). Silks, breeches, boots and caps are made in `web/riders.py` from each body's own skin and kit, let out and smoothed.

## How horse and jockey throw one another about

`keel-twin/lib/animal/gallop.cap` works the gallop out as two bodies. The horse is one stiff body that four feet push up, on and back, and tip. The jockey is a weight on two bent legs over the
irons. The legs push the irons down as hard as they hold the jockey up, so each moves the other. `keel-twin/programs/gallop_checks.cap` holds the answers to what has been measured:

| | Worked out | Measured | By |
|---|---|---|---|
| Croup, up and down, at 12.1 m/s | 160 mm | 168 ± 15 | [Walker and others 2016](https://rvc-repository.worktribe.com/output/1395675), five Thoroughbreds, six jockeys |
| Jockey's hips, up and down | 85 mm | 86 ± 13 | the same |
| Jockey against horse, up and down | 77 mm | 97 ± 21 | the same |
| Push on the irons, from least to most | 1,127 N | 1,055 N | the same, both feet added |
| Girth, up and down | 113 mm | 131 | [Horan and others](https://pmc.ncbi.nlm.nih.gov/articles/PMC8610270/), 223 rides |
| Hind and fore feet, greatest push | 13.3 and 14.2 N/kg | 12.3 to 13.6, 13.6 to 14.0 | [Self Davies and others 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6405464/) |
| Slowest to fastest in a stride, at 11.4 m/s | 0.22 m/s | 0.18 ± 0.07 | the same |
| Middle of the horse, up and down, at 17 m/s | 88 mm | 89 | Pfau and others 2006 (J. Exp. Biol. 209) |

**Taken from measurements:** when each foot lands and for how long (Witte, Hirst and Wilson 2006), how the weight is shared between front and back, how hard a foot pushes at its hardest.
**Set by us so that the answers agree:** how the horse's weight is spread along it, how stiff the jockey's legs are and how much they give, how nearly a push goes along the leg. So the first four
rows show that the model can move as real ones do, not that it foretold it.

**Where it does not agree.** The croup goes to and fro 56 mm and was measured at 108: a real back bends and the pelvis turns under it, and ours is stiff. The girth goes 17 mm and was measured
at 79; plates in the ground, which measured how little a horse's speed changes, allow about 20. Two studies differ on how far the middle goes up and down at 11 m/s (60 mm, and by our
reckoning from the other about 140); ours is 118. A jockey held only by springs and dampers cannot go to and fro as real ones do, so real ones must be working at it; that part of ours is still set by rule.

## How each jockey rides

![Down the back](images/riding.jpg)

`lib/perch.cap` puts each of the 24 on the horse that comes out of that. Each has legs and a back of their own, so no two ride alike. The hips rise and fall on the irons a little less than the
horse and a little later; the back rocks, which holds the head steadier than the hips; the arms go with the horse's neck, and push along it in a finish. `programs/perch_checks.cap` measures them:

| Over one stride at racing pace | Ours | Published on real horses |
|---|---|---|
| Hips, up and down | 76 mm, spread 6 | 86 mm, spread 13, riding out (Walker); 85 mm galloping (Horan) |
| Hips, to and fro | 51 mm | 61 mm and 33 mm, the same two |
| Head, up and down | 57 mm | 60 mm, 50 to 90, in races ([PMC12033360](https://pmc.ncbi.nlm.nih.gov/articles/PMC12033360/)) |
| Head, riding hard | 91 mm | none found for a finish |
| Hips with the horse, up and down | in step, 24 of 24 | in step, a little late |
| Hips with the horse, to and fro | opposite, 24 of 24 | opposite |

**Supposed:** the to and fro, how far the hands push in a finish (about 250 mm to and fro), how much jockeys differ, and how all of it changes from sitting still to riding hard.

## What is wrong or missing

- A stride's length stays the same at every racing speed, so a slower horse takes slower strides. Real ones shorten too. Feet do not slip on the ground.
- There are three builds of horse in five kinds of coat, not twenty-four different horses. White marks differ from horse to horse, but where a blaze or a sock ends goes with the build.
- Jockeys ride with hands and body alone: no whip, no looking round, no sway from side to side. The horse does not roll either.
- Every stride is like the last. A real horse's differ a little.
- Silks do not fall as cloth does; their folds are drawn and they shake by a formula. Cloth from `keel-cloth` would be the next step.
- No sound. No falls, no protests, no late scratchings. The barrier has no front gates that swing, and is not towed away: it goes out of sight after a minute.
- People in the crowd are sixteen, met again and again with their clothes dyed other colours, and from far off they are pictures, which show from near by. They turn to watch the race, all of them, but their dresses do not swing.
- Houses, flats and towers round the course are simple shapes with their windows drawn on.
- Not looked at beside real footage, frame by frame. How it runs on a telephone has not been tested.
