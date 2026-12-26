# Keel rowing

Crews that row on the Yarra in Melbourne, past the seven boathouses on its south bank. A boat goes because legs, backs and arms pull on a handle, a blade slips a little in the water, and
the crew's own weight moves up and down the slide. Nothing sets her speed.

![An eight on the Yarra](images/eight.jpg)

- `lib/shell`: the boats and the rowing machine. `lib/seated`: a person's body sitting in one, from the catch to the finish. `lib/stroke`: the pull, the blades and the water, a thousandth of a second at a time.
- `lib/rowers`, `lib/kit`: five invented people from Keel's shared bodies, in one-piece suits of our own colours. No club's name, crest, colours or rowers.
- `lib/boathouses`, `lib/boats`, `lib/timbers`: what is drawn. `web/`: the page. `page.sh` makes it all; `check.sh` runs the measurements and the training.

## Held to published measurements

Sculls and pairs are given the rate, height, weight and power of the crews in Holt and others 2020 (34 to 38 strokes a minute, <https://pmc.ncbi.nlm.nih.gov/articles/PMC7739831/>), and everything else has to follow.
Ours is first, theirs in brackets. No published figure has been changed to suit us.

| | speed, m/s | rises and falls by, m/s | mean pull on a pin, N | most pull, N |
|---|---|---|---|---|
| single, man | 4.65 (4.61) | 2.23 (2.27) | 252 (261) | 421 (497) |
| single, woman | 4.14 (4.18) | 2.00 (2.14) | 192 (199) | 340 (371) |
| pair, men | 5.19 (4.97) | 2.47 (2.71) | **661 (503)** | 1060 (968) |
| pair, women | 4.49 (4.32) | 2.16 (2.30) | **477 (367)** | 793 (694) |

Wrong still, and marked `NOT YET` by `check.sh`:

- With one oar each, the mean pull is about 30 in 100 too strong.
- The hardest pull comes 0.07 to 0.13 s too early, and blades take hold of the water too quickly (2 degrees of slip at the catch where 4 to 10 were measured).
- Three of the four boats are slowest near 0.5 s, not at 0.13 s: before the catch, not just after it.
- On the machine (collegiate rowers, <https://pmc.ncbi.nlm.nih.gov/articles/PMC3761858/>) the most pull is about 12 in 100 too strong, the drive 9 to 17 in 100 too long.

Other sources: drag of each kind of boat, Kleshnev, <https://ojs.ub.uni-konstanz.de/cpa/article/view/4054/3753>; lift and drag of blades, Caplan and Gardner 2007, <https://ojs.ub.uni-konstanz.de/cpa/article/view/3132/2911>;
how the trunk leans, <https://pmc.ncbi.nlm.nih.gov/articles/PMC10376464/>; weights and boats, Buckmann and Harris 2014, <https://pmc.ncbi.nlm.nih.gov/articles/PMC4174551/>; the machine, <http://eodg.atm.ox.ac.uk/user/dudhia/rowing/physics/ergometer.html>.
Supposed: how strong a back and a shoulder are for a body's size, how the effort is spread through the drive, every height in a boat, and the machine's flywheel (0.1001 kg m2) and sprocket (14 mm).

## Training

Before racing they go on the rowing machine, then build a stroke from its end: arms only, arms and body, half slide, the whole of it. Every moment is asked of `lib/possible`, which knows
what a body cannot do. It found, and we put right: short rowers folded themselves further than knees and hips go, so the body now sets how far forward each can reach; a sculler's hands went
through each other where the handles cross, so the left goes over the right; a hand went into the belly at the finish.
Left: thighs come 9 to 14 degrees further forward at the catch than it allows (its limit is 135). At the catch an upper arm presses 29 to 33 mm into a thigh in a scull and up to 51 with one oar each, where 20 is allowed for flesh.
With one oar each the outside forearm presses up to 88 mm into the belly at the finish, where 35 is allowed. `lib/limits` only notes these and mends none, because a rower's bones are placed on the handle and not posed.
Tried: finishing further from the belly takes 18 mm off that but makes the pull another 4 to 6 in 100 too strong; knees closer together free the arms with one oar each and put the thighs into the chest.

The page has the same drills, with a pause and square blades. The speed of each is worked out for that drill; the bodies in them are taken from the whole stroke, at the same place of the handle.

## The river

The river, trees, paths, other buildings and the city's towers are cut from Overture's open maps (16 December 2026). The boathouses' sizes come from there too, and what they look like from the City of Melbourne's
South Yarra Heritage Review (GML Heritage, 2024), volume 4, looked at and not copied. Their heights and backs are supposed. Princes Bridge is the digital twins' own, from `research/keel-twin`.
The bends of the river are followed at a steady place to starboard of the middle, which is our choice and not the river's traffic code.

Getting away from rest is a guess, brought up to pace over four strokes. `web/test/water.js` rows all four boats for forty minutes and requires that no oar goes over a bank and no two boats touch.

Not made: getting in and out, carrying the boat down, oars that touch, wind and wash, steering by the cox, and any sound.
