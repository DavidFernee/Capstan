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
people, clothes, hats and hair from `claude/project-thread-e10wh9` (#1419, at 5687660ff, people number 3). Nothing of theirs is copied here. When they change, run `page.sh` again.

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
licensed jockeys' are (156 to 168 cm, 50 to 55 kg). The silks
are Keel's own long-sleeved top (`keel-athletes/lib/tailor.cap`), cut to each jockey from loose cloth and worn through the whole stride in `programs/jockey_down.cap`, so they hang, fill with wind and
crease as cloth does. `web/riders.py` tucks them into the breeches, which are the lower half of a close suit, and draws the collar, waistband, boots, cap and goggles.

## What is heard

The page is silent until Sound is pressed. `programs/sound_down.cap` works every sound out, a metre from where it is made, and none is a recording: a hoof on turf and a horse's breath are `keel-twin`'s
(`lib/animal/hoofbeat.cap`, `crush.cap`, `breath.cap`), given a racehorse at the Cup's pace, and the crowd is 180 people, each with vocal cords that open and shut and a mouth that rings. `web/sound.js` plays each hoof when that
foot lands, later by a second in 343 m and weaker the further off it is, and adds up the crowd a block at a time by how many are there. Television's cameras hear from beside the rail, twelve metres from what they show.

- Cords go at 102 Hz (men) and 210 Hz (women) talking, 259 and 360 shouting ([Raitio and others, 2013](https://www.pure.ed.ac.uk/ws/files/14560064/Raitio_Suni_et_al_2013_Analysis_and_Synthesis_of_Shouted_Speech.pdf)).
- A shout is 82.3 dB a metre in front of the mouth, and a raised voice 66.5 (ANSI S3.5, as [Rindel and Christensen, 2012](https://www.odeon.dk/pdf/C118-IN12_Paper%20209_Rindel_Christensen.pdf), give it).
- On the lawn at the finish that comes to about 88 dB. No measurement at Flemington was found to hold it to.
- Supposed: the figures of turf, how many shout and how many talk. Missing: words, clapping, echoes off the stands, and the wind in a jockey's ears.
- The caller is the device's own voice, reading what the page says, so how good it is depends on the device.

## How horse and jockey throw one another about

`keel-twin/lib/animal/gallop.cap` works the gallop out from forces. Four feet push the horse up, on and back, and tip it. The jockey is a weight on two bent legs over the irons, which push down as
hard as they hold the jockey up, so each moves the other. The horse is taken to pieces: ribs, hindquarters, neck, head and six pieces of every leg, each with the share of the weight that was found when
[Buchner and others](https://doi.org/10.1016/s0021-9290(97)00005-5) weighed the parts of real ones. The feet settle only where the middle of all that weight goes, so when the legs swing forward the
trunk goes back. The back bows evenly from behind the saddle to the loin, and the pelvis turns under it at the last joint. `keel-twin/programs/gallop_checks.cap` holds the answers to what has been measured:

| | Worked out | Measured | By |
|---|---|---|---|
| Croup, to and fro, at 12.1 m/s | 95 mm | 108 ± 19 | [Walker and others 2016](https://rvc-repository.worktribe.com/output/1395675), five Thoroughbreds, six jockeys |
| Croup, up and down | 145 mm | 168 ± 15 | the same |
| Pelvis turns through | 17.6° | about 16° | the same |
| Jockey's hips, up and down | 85 mm | 86 ± 13 | the same |
| Jockey against horse, up and down | 116 mm | 97 ± 21 | the same |
| Push on the irons, from least to most | 1,137 N | 1,055 N | the same, both feet added |
| Back closes and opens at the last rib | 9.8° | 9.5° ± 1.3 and 9.8° ± 1.4 | [Hatrisse and others 2023](https://doi.org/10.3390/s23249625), four horses |
| Girth, to and fro | 59 mm | 79 | [Horan and others](https://pmc.ncbi.nlm.nih.gov/articles/PMC8610270/), 223 rides |
| Girth, up and down | 93 mm | 131 | the same |
| Slowest to fastest in a stride, at 11.4 m/s | 0.23 m/s | 0.18 ± 0.07 | [Self Davies and others 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6405464/) |
| Middle of the horse, up and down, at 17 m/s | 92 mm | 89 | Pfau and others 2006 (J. Exp. Biol. 209) |

**Taken from measurements:** when each foot lands and for how long (Witte, Hirst and Wilson 2006), how the weight is shared between front and back, how hard a foot pushes at its hardest, what each part weighs,
and how far the back bends.
**Set by us so that the answers agree:** when in the stride the back is most bowed, how stiff the jockey's legs are and how much they give, how nearly a push goes along the leg. So those rows
show that the model can move as real ones do, not that it foretold it.

**Where it does not agree.** Croup and girth go up and down less than was measured: a real horse's chest sinks between its shoulders, and ours does not. Two studies differ on how far the middle goes up
and down at 11 m/s (60 mm, and by our reckoning from the other about 140); ours is 123. A jockey held only by springs and dampers cannot go to and fro as real ones do, so real ones must be working at it;
that part of ours is still set by rule.

## How each jockey rides

![Down the back](images/riding.jpg)

`lib/perch.cap` puts each of the 24 on the horse that comes out of that. Each has legs and a back of their own, so no two ride alike. The hips rise and fall on the irons a little less than the
horse and a little later; the back rocks, which holds the head steadier than the hips, and rounds where a hip would have to fold further than hips go; the arms go with the horse's neck, and push along it in a finish, elbows outside the knees. `programs/perch_checks.cap` measures them:

| Over one stride at racing pace | Ours | Published on real horses |
|---|---|---|
| Hips, up and down | 82 mm, spread 11 | 86 mm, spread 13, riding out (Walker); 85 mm galloping (Horan) |
| Hips, to and fro | 49 mm | 61 mm and 33 mm, the same two |
| Head, up and down | 55 mm | 60 mm, 50 to 90, in races ([PMC12033360](https://pmc.ncbi.nlm.nih.gov/articles/PMC12033360/)) |
| Head, riding hard | 52 mm | none found for a finish |
| Hips with the horse, up and down | in step, 24 of 24 | in step, a little late |
| Hips with the horse, to and fro | opposite, 24 of 24 | opposite |

**Supposed:** the to and fro, how far the hands push in a finish (about 250 mm to and fro), how much jockeys differ, how stiff their legs and backs are (chosen so that hips and head move as measured), and how all of it changes from sitting still to riding hard.

## What is wrong or missing

- A stride's length stays the same at every racing speed, so a slower horse takes slower strides. Real ones shorten too. Feet do not slip on the ground.
- There are three builds of horse in five kinds of coat, not twenty-four different horses. White marks differ from horse to horse, but where a blaze or a sock ends goes with the build.
- Jockeys ride with hands and body alone: no whip, no looking round, no sway from side to side. The horse does not roll either.
- Every stride is like the last. A real horse's differ a little.
- How hard the wind pulls at silks is a guess (14 m/s² back), since nothing was found that measured it. Their finest creases, and the way they shake, are drawn and not worked out.
- No falls, no protests, no late scratchings. The barrier is not towed away: it goes out of sight after a minute. How its front gates are made and how fast they spring open are supposed.
- People in the crowd are sixteen, met again and again with their clothes dyed other colours, and from far off they are pictures, which show from near by. They turn to watch the race, all of them, but their dresses do not swing.
- Houses, flats and towers round the course are simple shapes with their windows drawn on.
- Not looked at beside real footage, frame by frame. How it runs on a telephone has not been tested.
