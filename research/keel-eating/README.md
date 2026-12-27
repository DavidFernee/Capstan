# Keel eating: people who eat and drink

The people are Keel's shared ones (`research/keel-athletes`, `keel-visage`, `keel-hands`). There is no body, face or hand here: this works out where the arms,
hands, jaw, tongue and throat are at each moment, and hands that to them. When they get better, so does this.

```java
Meal m=eating_floss(b,face,standing_pose(),1,floss(seed,FLOSS_WIDE,FLOSS_TALL),BOTH_WAYS,seed,60000);      // fairy floss on a stick in the right hand
Eating e=m.at(base,ms);                             // `base` is what the rest of them is doing at that moment: standing, sitting, walking
a.pose=e.pose;  a.hands=e.hands;  a.l.pulls=fed(looks_of(b,face),pulls_of(face),e.jaw);
for each Morsel q in m.taken: q.at, q.place, q.ml, q.bitten                                // when each bite or tuft came off, where, how much, and how
Floss left=m.food_at(ms);                           // what is left on the stick

Drinks d=drinking(b,face,base,1,stands,150,24,2,seed);   Drinking g=d.at(base,ms);           // 150 ml in a tumbler, two sips of 24 ml
Drinks c=drinking_mug(b,face,base,1,stands,250,24,2,seed);                                   // the same, from a mug by its handle
a.l.pulls=round_rim(looks_of(a.b,a.l),pulls_of(a.l),e.jaw,d.v.wall);                             // the lips close round the rim, with nothing open beside it

Spooned y=spooning(b,face,base,1,stands,6,3,SWALLOWED,seed);     // yogurt from a bowl; `stands` is where the middle of the bowl's foot is
Spooned f=forking(b,face,base,1,stands,4,3,40,seed);             // food of hardness 40 from a plate, chewed
Dinner k=dining(b,face,base,1,stands,4,3,60,seed);  Dining c=k.at(base,ms);     // food on a plate, cut with a knife in the right hand and eaten from a fork in the left
Spooning e=y.at(base,ms);                                        // the pose, both hands, the jaw, where the spoon is, and whether there is food on it
```

| File | What it does |
|---|---|
| `lib/arms` | Grips made by the hand's own muscles; an arm brought to where a hand must be; how far each joint is then bent |
| `lib/reach` | A hand's way there and back; of all the ways to hold a thing somewhere, the one easiest on the wrist |
| `lib/floss`, `lib/meal` | Fairy floss that gets smaller where it is taken, and somebody eating it |
| `lib/sip` | Drinking from a tumbler, or from a mug by its handle, tilted as far as the water in it needs |
| `lib/spoon` | Eating from a bowl with a spoon, or from a plate with a fork |
| `lib/dinner` | Food held down with a fork, cut with a knife and eaten, both hands at once |
| `lib/clear` | How near anything is to the face and to anything else, and how a face squeezes floss |
| `lib/spun` | Fairy floss as it looks: sheets of fine thread wound over one another, a short fringe, and light that glows through it |
| `lib/served` | A clear glass with a clear drink in it, and a glazed mug, as things to photograph |
| `lib/laid`, `tableware`, `cutlery` | Food, spoon, bowl, plate, knife and fork as things to photograph |
| `programs/spun`, `programs/cups` | The floss, the mug and the glass by themselves |
| `programs/cloud` | The floss as a mesh for a game, with the way its threads run at each corner |
| `../keel-visage/lib/chew` | Biting, chewing, melting and swallowing, as numbers over time |
| `../keel-hands/lib/pinch`, `cupped`, `penned`, `guided` | A stick between thumb and two fingers, a hand round a tumbler, a handle held as a pen is, and a knife's with the index finger along the top, each held by muscle until the forces balance |

## Measured, and guessed

| Measured | Source |
|---|---|
| Chewing: time to open, shut and rest, how far down and sideways, at the start, middle and end of a mouthful | ten adults, gelatine 20 mm across, [PMC7878268](https://pmc.ncbi.nlm.nih.gov/articles/PMC7878268) |
| The airway shuts 179 ms after the hyoid sets off, for 436 ms | 38 adults, [10.1044/2019_JSLHR-S-18-0448](https://doi.org/10.1044/2019_JSLHR-S-18-0448) |
| The larynx rises 25.7 mm and goes 6.7 mm forward | 21 adults, 5 ml, [PMC5330896](https://pmc.ncbi.nlm.nih.gov/articles/PMC5330896) |
| Reaching, lifting, drinking and putting back take 1.21, 1.15, 1.71 and 1.77 s | 20 adults with a tumbler, [PMC1562432](https://pmc.ncbi.nlm.nih.gov/articles/PMC1562432) |
| At the lips the elbow is bent 136 degrees and the upper arm raised 53.5 forward and 39.3 out, about 62 up from hanging; ours comes to 68 to 72 with a tumbler, and to 72 to 75 with a mug, the elbow at 133 to 136 and 139 to 143. It was 62 with a tumbler only while the elbow was held across the chest, which people do not do | the same twenty adults; the 62 is worked out from their two angles |
| With a spoon the elbow is bent 96 to 129 degrees and the forearm turns 81; ours is bent 91 to 133 and turns 127 to 133 | 45 seated adults eating yogurt, [PMC8553040](https://pmc.ncbi.nlm.nih.gov/articles/PMC8553040) |
| A wrist bends 36 degrees to the little finger's side | our middle value: 28 in 120 adults ([abstract](https://synapse.koreamed.org/articles/1122791)), 39 ([10.1177/1558944717730604](https://doi.org/10.1177/1558944717730604)), 40 in everyday tasks ([Mayo Clinic](https://mayoclinic.elsevierpure.com/en/publications/functional-ranges-of-motion-of-the-wrist-joint/)) |
| A mug's handle for two fingers is 35 to 45 mm high inside, and stands 25 to 30 mm from the wall; ours is 40 high and 31 deep, for everybody | a potter's own figures, [Old Forge Creations](https://oldforgecreations.squarespace.com/blog/mug-handles) |
| A mug's handle is one smooth curve like an ear, thickest where it leaves the wall under the lip, thinner all the way down, and its ends flow into the wall; it stands out roughly 30 to 38 mm and is 45 to 65 mm high over all. These are read by eye off the photographs, against a mug of ordinary size. Ours is 8.5 mm thick above, 7 at the fingers and 5.5 below | three photographs on Wikimedia Commons: "PlainMug.jpg" by Henning Makholm and "Coffee mugs cups.jpg" by Jon Sullivan, both public domain, and "Vintage VICTOR Coffee Mug.jpg" by Quercus acuta, CC BY-SA 4.0 |
| Fairy floss weighs about 0.05 g to the ml | [Physics World](https://physicsworld.com/a/the-physics-of-candyfloss-on-earth-and-in-space/) |

No measurement was found for these, so they are guesses, and marked as such in the code: how long floss takes to melt in a mouth and how it tears; how deep a
bite of it goes; how the number of chews goes with the size of a mouthful; how far a cheek fills; what the tongue does; how far a head tips back; the shape and size of the fork and the plate, how steeply
a fork goes in (52 degrees); how hard the lips are gathered round a rim; everything about the knife, the cutting and the food cut and how far past the lips; how far
a tumbler leans in a hand (17 degrees at the table and 37 at the lips, which is what lets the elbow stay down and out); and much of the mug: its size (84 by 102 mm, an ordinary mug's, the same for everybody), how much wider than thick its handle is (7 mm), how high it is on the wall, and that it
rolls 24 degrees in the fingers between the table and the lips. Index and middle finger go through the handle, the thumb is on top and the other two are below, as in photographs of people with mugs, and
each hand finds its own hold on it (`hold_of`): how the handle leans across the fingers and how far along them it lies, how far ring and little finger drop away, how far the tips curl, and how much room a slim index finger leaves under the upper arm. Held one way throughout, either the wrist was bent too far at the table or the elbow was nearly as high as the shoulder. A tumbler goes faster on its way than the twenty adults' did: up to 830 mm a second
against their 273 to the mouth, though the times taken are theirs.

## What is checked

`sh research/keel-eating/check.sh`, about three and a half minutes on four cores. It goes through whole meals and drinks of women and men, either hand, standing and sitting, and fails if

- a wrist, forearm or elbow is bent further than people's go, or an arm does not reach;
- a hand, stick, tumbler, spoon or fork is in the face, a spoon, fork or knife goes through its dish, the knife, the fork or either hand goes through another, a full spoon tips more than 12 degrees, a finger is in the tumbler or the table, or floss is in the face once squeezed;
- a finger is more than 3 mm in a mug's handle, about what its flesh gives. The handle is measured along the line and the section it is drawn with. The most found is 2.5; while the mug rolls the thumb is eased off it by up to 5 degrees, a guess;
- a drop would be spilt on the way, or the water is not at the lip while it is drunk;
- chewing is off the measured counts, the lips part while chewing, or any part of the mouth jumps.

`within` goes through the same meals, a moment every 400 ms, by the rules every Keel body is drawn within (`keel-athletes/lib/limits.cap`), and fails if any pose had to be put right.

## Size

The compiler takes 250,000 syntax nodes in a program, and the shared people nearly fill that. So `sources.sh` has four lists: `CHECKING` (bodies, faces and hands,
with nothing to photograph), `EATING` (pictures with floss, glass and mug), `SPOONING` (pictures with spoon and bowl) and `DINING` (pictures with plate, knife and fork).

The people in the pictures are `anyone`, by a number, so build, age, background, face, skin, hair and eyes belong together; use another number for each picture. They wear T-shirts, because an arm brought up to the mouth tears a singlet. `dressed_clear_of` (`lib/laid.cap`) dresses somebody in a singlet before the arm comes up: otherwise the arm sweeps a singlet off the chest.

## What is not done

- The jaw's movement sideways, the filled cheek, the tongue and the larynx are worked out but not yet seen: the shared face and neck have still to place them
  (`chewed`, `tongued`, and `larynx` in hundredths of a millimetre).
- Nobody has been filmed eating while walking. Clothes and hair are not checked against the food.
- Glass bends and mirrors light by Snell's and Fresnel's laws, with 1.52 for glass and 1.33 for a drink, but sunlight goes straight on through it, only dimmed: the bright lines that a full glass throws on a table are missing.
- How far light goes in floss, how many threads are drawn and how they turn are set by eye beside two photographs named in `lib/spun.cap`. Glaze is by eye too.
- An arm here bends by whole degrees, so a cup at the lips would rock by as much. The lips steady it, by up to two degrees, and so it can be that far out of line with the hand.
- Water does not slosh; it only lies level. Floss does not pull out into strands.
- A spoon turns the forearm further than the 45 adults did, and bends the wrist back up to 51 degrees against their 25 to 32.
- Inside the mouth itself, within 32 mm of the middle of the lips, nothing checks a spoon or fork against teeth or cheeks.
- With knife and fork the upper arm is up to 47 to 62 degrees from hanging, and about 45 while cutting. No measurement was found to hold that against.
- At the lips a mug bends the elbow to 139 to 143 degrees, close to the 145 that is its limit here, against 136 with a tumbler.
- A picture shows what is cut from the food and what has been eaten of it; the checks still take the food as whole. The dinner is a plain slab, about 15 mm thick, and nothing lies beside it.
- How hard food is to cut is not worked out: a cut takes four strokes, stops about 4 mm above the plate, and what is left is taken to pull apart.
- The same holding and lifting by the robot hands: the spoon is handed over, the rest is not started.
