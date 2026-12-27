# Horses

**Status:** experimental prototype, on #1224. Riderless. Not veterinary, and no vet has seen it.

![Smoky, a grey Waler](images/waler-head.jpg)

A horse is made by saying what breed it is, how old, and how big:

```
match(horse(Breed.Waler, years(7), hands(15,2))) {
    case Foaled(h)    { h.coated(0);  Bones b = h.posed(h.gaits(millimetres_a_second(11000)), phase); }
    case Refused(why) { println(why); }       // "a Shetland pony of 16.0 hands is outside the breed: 7.0 hands to 11.2 hands"
}
```

- **Breed:** Waler, Thoroughbred, Arabian, StockHorse, QuarterHorse, Clydesdale, Percheron, Shetland.
- **Age:** `years(n)` or `months(n)`, from birth to 45 years.
- **Size:** height at the withers *when grown*. A foal is given the size it will be, and stands as high as a foal of that age does.

These change the animal, not its scale: a foal is long in the leg and short in the neck; a draught horse has bone and feather; an old horse's back sinks and its face greys.

## Libraries

| File | What it does |
|---|---|
| `animal/breed` | Breeds with published heights and weights, growth by age, coats |
| `animal/horse` | The constructor; a skeleton of four jointed legs, back, neck and head, posed for any stride |
| `animal/tape` | Measures a horse as drawn, and alters one until it measures what was asked |
| `animal/nature` | A horse's temper, and what that has its ears, eyes, neck, tail and legs doing |
| `animal/troop` | Twelve Walers, each with its own build, coat, age, lead, stride and nature |
| `animal/gait` | Walk, trot, canter and gallop: which foot is down, and when, at any speed |
| `animal/gallop` | A gallop worked out from forces: the horse in pieces with the weights real ones have, pushed up, on and back, and tipped, by four feet, with a back that bows and somebody standing in the irons. `h.heaves(speed,jockey_of(55))` and the horse gallops so from then on; without it the gallop is drawn as before. `programs/gallop_checks.cap` holds it to published measurements, and `keel-racing/README.md` has them side by side |
| `animal/flesh`, `animal/body` | Muscles as shapes that melt together, the skin over them, head, hooves, coat, mane and tail |
| `animal/relief` | Veins, tendons, ribs, creases and the furrows between muscles |
| `animal/soft` | The gut in its sling, the ribs, and the muscles as they pull |
| `animal/life` | What a horse needs, and what that has it do |
| `animal/hair` | The lie of a coat, single hairs along it, and their shine |
| `animal/tress` | Long hair that hangs still and slides over the horse, for one that stands or walks |
| `animal/stream` | Long hair moved through time by its weight, the air and what it grows on, for one that goes. It knows nothing of horses: any animal can use it |
| `animal/mob` | Horses in company, what they do to each other, and the dust from each foot |
| `render/land` | Dry ground, stones, grass, hills, dust, and a lens with a depth of focus |

**For riders:** `Mob.seats` gives, for every horse and frame, where the saddle, both stirrup irons and the bit are, and how far the back is tipped.

## Made to measure

![Major, a Waler of 15.2 hands](images/waler-side.jpg)

Any horse can be altered until it has the measurements asked for:

```
List<int> tape = new List<int>(TAPED, 0);    // 26 places; 0 where nothing was taken
tape[0] = 1549;  tape[15] = 1830;  tape[17] = 600;  tape[23] = 201;      // height, girth, head, cannon, in mm
int rounds = tailored(h, tape, roots());
```

or `horse_fit 0 108 61 0  0 1549 15 1830 17 600 23 201`. Those four come out exact. Asked for all 26, the four surveyed breeds are within 2 mm on every one, and the twelve horses of the troop within 3 mm.

Numbers 0 to 25 below are the ones a tape can set. Lengths are hundredths of the height at the withers, taken from the drawn flesh at the places where surveys marked living horses.

| No. | Landmark | Surveys | Waler | Thoroughbred | Arabian |
|---|---|---|---|---|---|
| 0 | height at the withers | 100.0 | 100.0 | 100.1 | 100.0 |
| 1 | withers to point of shoulder | 37.4 ± 1.8 | 37.4 | 37.5 | 37.4 |
| 2 | shoulder to elbow (humerus) | 17.8 ± 1.6 | 17.8 | 17.8 | 17.7 |
| 3 | elbow to mid-knee (radius) | 27.8 ± 1.8 | 27.8 | 27.8 | 27.8 |
| 4 | mid-knee to fetlock (fore cannon) | 18.1 ± 1.2 | 18.1 | 18.2 | 18.1 |
| 5 | fore fetlock above the ground | 11.0 ± 0.7 | 11.0 | 11.0 | 10.9 |
| 6 | hip to stifle (femur) | 29.7 ± 2.3 | 29.7 | 29.7 | 29.8 |
| 7 | stifle to mid-hock (tibia) | 33.0 ± 2.6 | 33.0 | 33.0 | 33.0 |
| 8 | mid-hock to fetlock (hind cannon) | 22.2 ± 1.7 | 22.2 | 22.3 | 22.1 |
| 9 | hind fetlock above the ground | 11.2 ± 0.8 | 11.2 | 11.1 | 11.3 |
| 10 | withers to breastbone | 46.3 ± 1.8 | 46.3 | 46.4 | 46.4 |
| 11 | croup above the ground | 99.8 ± 2.0 | 99.8 | 99.8 | 99.8 |
| 12 | withers to croup | 49.6 ± 3.0 | 49.6 | 49.5 | 49.5 |
| 13 | croup to flank | 35.0 ± 2.5 | 35.0 | 35.1 | 34.8 |
| 14 | point of shoulder to buttock | 100.0 ± 3.0 | 100.0 | 100.1 | 100.0 |
| 15 | round the girth | 115.5 (Arabian 120.8) ± 4.0 | 115.5 | 115.6 | 120.8 |
| 16 | round the middle of the neck | 62.1 ± 4.0 | 62.1 | 62.2 | 62.0 |
| 17 | head, poll to lips | 39.2 ± 2.0 | 39.2 | 39.3 | 39.0 |
| 18 | head, across the brows | 14.4 ± 1.2 | 14.4 | 14.5 | 14.5 |
| 19 | across the points of shoulder | 27.2 ± 1.8 | 27.2 | 27.1 | 27.2 |
| 20 | across the hips | 33.3 ± 2.0 | 33.3 | 33.4 | 33.3 |
| 21 | round the forearm | 26.2 ± 2.2 | 26.2 | 26.2 | 26.1 |
| 22 | round the knee | 20.6 ± 1.2 | 20.6 | 20.7 | 20.6 |
| 23 | round the cannon | 12.4 ± 0.8 | 12.4 | 12.4 | 12.4 |
| 24 | round the fetlock | 17.3 ± 1.2 | 17.3 | 17.3 | 17.2 |
| 25 | notch of the eye to the jaw | 17.9 ± 1.2 | 18.0 | 17.9 | 18.0 |
|  | elbow above the ground | 56.8 ± 2.0 | 56.9 | 56.9 | 56.8 |
|  | breastbone above the ground | 53.1 ± 2.0 | 53.7 | 53.7 | 53.6 |
|  | slope of the shoulder | 56° ± 4° | 57° | 56° | 56° |
|  | shoulder joint | 102° ± 5° | 98° | 98° | 99° |
|  | elbow joint | 115° to 145° | 127° | 127° | 128° |
|  | knee | 180° ± 3° | 180° | 180° | 180° |
|  | hip joint | 94° ± 8° | 94° | 94° | 94° |
|  | withers, lowest of the back, croup | 153° (Arabians and Thoroughbreds) | 159° | 158° | 158° |
|  | the back at its lowest | 94.4 and 96.6 (Lipizzaners) | 95.5 | 95.3 | 95.3 |
|  | stifle joint | 125° ± 6° | 125° | 125° | 125° |
|  | hock joint | 145° ± 4° | 146° | 146° | 146° |

- **Exact means exact to the target.** The target here is the average of surveys. For a real horse it would be that horse's own tape. Nobody has measured one for this yet.
- **No horse could have every average at once.** The averages come from different animals and do not quite close. Lengths, girths, the slope of the shoulder and the stifle are set, and the other angles follow. With these bones and this shoulder the elbow comes to about 127 degrees. The three surveys that give it say 115, 138 and 145, so it is held to that range. It was first held to 141, the mean of two of them, which it cannot reach.
- **The depth of the head** was drawn by eye at first and was about 6 cm too shallow, which made the whole head look small. It is now held to twelve measured skulls, whose jaws are 50.8% as deep as the skull is long. They were of the Standardbred type, and that a skull is nine tenths of the head with its lips on is supposed.
- **No survey of Walers was found.** The Waler is built as an average riding horse. That is a supposition.
- **Quarter Horses, draught horses and Shetlands** have no bone survey here, and are held to published weight. Draught horses are held to surveyed girth, length and neck too.
- In a newborn, six leg bones are within 10% of measured foals for their height. The humerus was corrected to those foals.

## Size and weight

| | Age | Stands | Girth, cm | Length, cm | Weight, kg | Weigh-tape rule | Published, kg |
|---|---|---|---|---|---|---|---|
| Waler | 8 years | 15.2 hands | 181 | 157 | 433 | 437 | 438 |
| Thoroughbred | 8 years | 16.0 hands | 187 | 162 | 478 | 482 | 500 |
| Arabian | 8 years | 14.2 hands | 178 | 147 | 371 | 393 | 425 |
| Australian Stock Horse | 8 years | 15.1 hands | 178 | 154 | 413 | 417 | 416 |
| Quarter Horse | 8 years | 15.0 hands | 187 | 160 | 467 | 474 | 488 |
| Clydesdale | 8 years | 17.2 hands | 229 | 188 | 862 | 830 | 851 |
| Percheron | 8 years | 17.2 hands | 231 | 191 | 878 | 861 | 851 |
| Shetland pony | 8 years | 10.1 hands | 144 | 124 | 210 | 219 | 190 |
| Waler | 0 months | 9.3 hands | 88 | 75 | 54 | 49 | 43 |
| Waler | 3 months | 11.2 hands | 117 | 92 | 112 | 106 | 122 |
| Waler | 6 months | 12.3 hands | 137 | 109 | 180 | 173 | 192 |
| Waler | 12 months | 14.0 hands | 155 | 126 | 262 | 255 | 275 |
| Waler | 2 years | 15.0 hands | 174 | 145 | 373 | 371 | 389 |
| Waler | 20 years | 15.2 hands | 181 | 156 | 426 | 433 | 438 |
| Waler | 30 years | 15.2 hands | 180 | 156 | 415 | 425 | 438 |

*Published* is the breed's weight, scaled by the cube of height and by age. For the Waler and Stock Horse none was found, so theirs is the weigh-tape rule on the surveys' average girth and length; the drawn volume agrees with it, which is a check on the volume and not on real Walers. An earlier version guessed 500 kg for the Waler. The Arabian comes out 13% light and the Quarter Horse 4%.

## Natures

![Six of the troop loose together in the morning](images/waler-muster.jpg)

A nature is six traits: nervy, forward-going, short-tempered, curious, easy-going, bold. With the pace and the time, they decide what a horse is doing at any moment. Nothing is recorded and played back.

| | Nature | Its own trick |
|---|---|---|
| Major | Steady and bold | Two slow, grave nods |
| Tinder | All fire, never still | Throws his head up three times |
| Parson | Asleep if he can be | Nods off, and wakes with a start |
| Vinegar | Ears back; dislikes company | Snakes a low neck, ears flat |
| Magpie | Must see everything | Tilts her head to look with one eye, then the other |
| Bullet | Must be in front | Roots his nose out and pulls |
| Old Tom | Long-striding, unhurried | Lifts his nose and yawns |
| Flinch | Frightened of his own shadow | Starts, freezes and trembles |
| Smoky | Young, and everything is new | Shakes his head hard, ears flapping |
| Duchess | Old, cross, and knows her own mind | Swings round to glare at her own flank |
| Banjo | An ordinary good horse | Rubs his nose on his knee |
| Copper | Easily bored | Weaves from side to side |

![The twelve, each in the middle of its trick](images/waler-tricks.jpg)

The names are made up, and so are the tricks, though horses do all of these things. `horse_trick WHO FRAME WIDE LOCKS` draws one. In company, a short-tempered horse lays back its ears at a close neighbour, a nervous one leans away, and a curious one looks across. Standing, each has its feet where it last put them, shifts its weight, and changes legs one at a time; the calmer ones put their heads down and graze. At the gallop each has its own lead, length of stride, place in the line and way of wandering.

What a sign means follows the RSPCA's guide to horses' body language and published ethograms: ears forward when attending, flat in threat; head low, ears to the side, a slack lip and a rested hind leg when dozing. How often each happens, and how the traits weigh on it, is supposed. **It is a performance, not a mind.**

## Belly, ribs and muscles

![Bullet at the gallop: the flank drawn up, and filled](images/waler-belly.jpg)

| What | How it goes | From |
|---|---|---|
| The gut | Rides in the belly as a weight on a damped spring, about 100 mm from end to end at 9 m/s. It goes back as the horse breathes out, hardest as the forefeet land | Young and others, *J. Exp. Biol.* 166 (1992). They worked the 100 mm out; it was not measured |
| Its fall | Not told to it: the spring alone has it falling as the forefeet land, which is what that paper worked out for real horses | the same |
| The ribs | Out and in on each side by 40 and 47 mm (10th and 16th ribs) at a walk, 33 and 34 at a trot. One side goes out as the other goes in. At the canter and gallop, 25 to 35 and 23 to 46 mm on the leading side, and more on the other | *Equine and Comparative Exercise Physiology*, "Thoracic geometry changes during equine locomotion" |
| The rump and thigh | The gluteal pulls from just before its hoof lands to about when it lifts; the biceps of the thigh starts sooner | ten horses at the canter, *Animals* 13 (2023) 1755 |
| Shoulder, triceps, hamstring | The part of the stride each works in, in words only | seven Thoroughbreds, PMC10218737 |

The markings of the muscles now travel with the shoulder, elbow and stifle, deepen as the muscle pulls, and show strands that a resting horse does not. After a hoof strikes, the flesh above it shakes for a quarter of a second. Each trooper has its own belly: Parson and Duchess hang low, Tinder is tucked up.

**Supposed:** the spring's own rate (2.1 a second); that the outline shows seven tenths of the gut's movement, which moves the flank 56 mm at 9 m/s; how far a muscle swells (5% to 30% of its width, and a third more in relief); that the swelling comes a twentieth of a stride after the nerve's signal; the shaking; how much further the ribs go on the side that does not lead; and that timings from the canter hold at other gaits, stretched to how long the foot is down.

![Major standing, Magpie at the trot](images/waler-skin.jpg)

**Under the skin.** Some thirty muscles are drawn as rounded bodies that lie together under a skin that does not follow the folds to the bottom. They were grooves before, and looked like seams in a cover. Their places are by eye.

**Set beside real horses.** On 25 December the pictures were compared, by eye, with photographs and a film on Wikimedia Commons: a black Ukrainian Riding Horse at the trot, a chestnut in a paddock, and lean bay mares at a trough, filmed by the US Forest Service in desert light. Four things were wrong and were changed: the back dipped too far between withers and croup; the thigh was cut into strips where a real one is a single mass; the hip was a knob and is a ridge with a hollow before it; and the coat was one brown where a bay goes golden at the flank and shines in bands. Nothing was copied from them, and nothing was measured on them.

`horse_soft WHO MMS` prints the belly line and the pulls through a stride.

## Needs

A horse left to itself (`animal/life`) keeps a few stores from second to second: water, food, dung, the heat of its body, sweat on its coat, weariness and fear. They decide what it does next, and they show.

| | What it does | What it was held to |
| :--- | :--- | :--- |
| Eats | Forelegs apart, head down; the jaw goes round and round, with a tug at each bite. It stops when full, thirsty, frightened, or in need of dunging. Every few mouthfuls it walks on, one forefoot past the other | 60 chews a minute; 43 and 84 have been counted |
| Drinks | Head to the trough, lips closed; each swallow runs down the neck and the ears go back with it. It stops after 22 litres (supposed) | 75 swallows a minute of 200 ml; 65 to 90 of 150 to 250 were counted. About 30 litres a day |
| Dungs | Tail up, quarters a little under; 9 to 13 lumps, in ones and twos | 8 to 12 heaps, 15 to 20 kg a day |
| Flies | Swishes its tail, twitches its skin, stamps, throws its head round, shakes it, flicks an ear | A minute: 29 and 47 swishes, 14 and 34 twitches, 6.6 stamps and 3.7 throws of the head. The troop give 34, 22, 6.3 and 3.6; a bad-tempered horse does more |
| Heat | Breathes faster and deeper, nostrils wide; sweats dark at the neck, elbow and flank and then all over; lathers where skin rubs; its veins stand up | 37.2 to 37.8 degrees and 8 to 16 breaths a minute at rest; 40 to 50 breaths a sign of heat stress; danger from 41 degrees; 10 to 15 litres of sweat an hour |
| Tires | Head sinks, ears fall sideways, lip and lids hang; it can go no faster than it is fit for | Supposed |
| Thirsts | Flank drawn up, eye hollow, head low | Walers went up to 60 hours without water |
| Under fire | Head high, whites of its eyes, ears every way, dances and trembles; stops eating at once, and empties itself | Supposed |

`programs/horse_day.cap` tells a day in words. In a paddock Major drinks 27 to 30 litres and leaves 10 heaps. Ridden to Beersheba (30 hours on the lines without water, a night's march, a day's wait), he is 60 litres short, 12 in the hundred of his weight; the trot, canter and four minutes' gallop under 130 kg take him from 38.1 to 41.3 degrees and 102 breaths a minute, and leave him good for less than half the speed he set out with; at the wells he takes 21 litres at a draught. `programs/horse_alive.cap` draws each of these, the horse among its flies, in the charge, and led away afterwards.

The horses in the charge (`programs/horse_line.cap`) carry all this with them: each comes to it 46 hours dry, trots, canters, and sweats, blows and takes fright as it gallops.

**What it leaves** (`animal/dung`). Until 25 December these were nine round balls. They were redrawn from *Pferdeapfel 01 ies.jpg* (Frank Vincentz, Wikimedia Commons), by eye. A lump is a blunt cushion, bent and uneven. Where two touch they press flat against each other and against the ground; many are torn at one end, where they parted, and show chewed stalks. They are greener after grass, wet and dark when fresh, and pale as they dry. A horse short of water leaves small hard ones that roll apart, and a frightened one leaves them slack. Each heap comes to about 1.9 kg. It stays where it fell when the horse walks on. `programs/dung_photo.cap` draws one close to.

**Walking on at grass.** Every few mouthfuls the hind foot comes up and the forefoot passes its fellow, 460 mm at a time, and the hooves stay where they are set. In half an hour Major covers about 100 metres. A quarter of the places where horses in a published study (Shingu and others, 2010) fed were left after one bite; how often ours step is supposed.

**A start.** When something goes off (`Life.startled`, or `Mob.bangs` for a group) a horse does nothing for 0.15 to 0.2 seconds. Then it drops on its legs, its head comes up within about a second, and if it is badly frightened it shies away from the noise, each hoof lifted to do it. It stands and stares with both ears at the place, hardly breathing, for three to six seconds; blows; and when nothing more comes, licks its lips and lets its head down. A nervous horse is quicker off the mark and a bold one starts less, and each time less than the last. The signs (ears on the object, wide nostrils, raised neck, snort, stopping, stepping aside) are those that studies of frightened horses score. How long each lasts is supposed.

![Four of the troop as a shell bursts a long way off](images/waler-herd.jpg)

`programs/horse_herd.cap` has four of the troop at grass when a shell bursts a long way off.

It does not stale, sleep, sicken or die, and the grass and water do not go down.

## Running away

![Three of the troop bolt from a shell; Major stands](images/waler-bolt.jpg)

A horse at a steady pace is drawn from its speed and its place in the stride. One that starts, turns, changes pace and stops needs a past, so its whole run is laid out beforehand (`animal/bolt`): first the way its body goes, then each hoof. A hoof comes down where the body will pass over it, and stays there until it is lifted. The pace passes through canter and gallop on the way up and trot and walk on the way down.

| | Held to |
| :--- | :--- |
| Gains speed | 4.8 m/s a second here. Polo ponies reached 6, and above 5 m/s no more than 30 watts a kilogram allows (Williams and others, 2009) |
| Slows | No more than 23 watts a kilogram (the same) |
| Turns | Within a grip of 0.6 of its weight; 0.6 to 0.7 fitted polo horses (Tan and Wilson, 2011) |

**Who runs.** When something goes off (`Mob.bangs`), a horse that is both nervous and badly frightened bolts half a second or so after its start. One that sees another go is likelier to follow, the more so the nearer it is; and a bold horse standing by makes it less likely, as an experienced companion did in an Aarhus study. So Flinch goes first, and Tinder and Magpie after her; Major, Bullet and Old Tom stand. Without Flinch, nobody runs. They keep clear of one another, pull up twenty to thirty metres off, come round to face the noise, stand high-headed with their tails up, and blow. Which traits count, and by how much, how fast they go and how far, is supposed. A tied horse does not run, nor break its rope.

`programs/horse_stampede.cap` draws it, `programs/horse_bolt.cap` lists one horse's footfalls, and `programs/run_checks.cap` checks both this and the charge: through a whole bolt no hoof on the ground moves more than 4 mm, and every leg reaches its hoof.

It leans into a bend by moving its body over its feet, not by tilting. It does not buck, rear, slip or stumble. It is not a vet's model.

## Hair

![Manes and tails, still and streaming](images/waler-hair.jpg)

A few hundred guide hairs are each bent, joint by joint, by weight and wind, and pushed out wherever they meet the horse. Thousands more are grown between them and drawn together into locks. Whether real hair bends this much was judged by eye.

## On film

`Mob.shutter` says how long the film is open. Every corner of a horse is then carried to where its own bone will have taken it, and the picture is smeared by that much, as the ground is by the speed. The method is from memory of McGuire and others (2012), and nothing checks the blur against a camera.

**Beside two grazing bays.** Later on 25 December the horses were set beside two photographs on Wikimedia Commons, *BayMare.jpg* and *Horses, Castlewellan Road, Clough, May 2010 (01).JPG*, again by eye. A grazing horse stands with its forelegs apart, and reaches forward with its neck; ours stood square, with its neck too steep. A coat's shine is broken up and mostly in the coat's own colour; ours was a pale patch with an edge. The stifle runs into the flank without a knob, and there is no dent before the hip. All four were changed, and every build was fitted to its measurements again. The muzzle still stops about a hand above the ground, at the height of the grass, and the neck is straighter than a real one.

**The gallop set beside a measured one.** Until 26 December the gaps between the feet at a gallop were supposed, and strides a second came from four horses that do not go so fast. Against nine Thoroughbreds that galloped with a sensor on each hoof (Witte and others, 2006):

| | Measured | Before | Now |
|---|---|---|---|
| A stride at 9 m/s | 495 ms | 537 ms | 495 ms |
| A stride at 17 m/s | 415 ms | 349 ms | 414 ms |
| No foot down | 27% to 29% | 28% | 28% |
| Two feet down, at 9 m/s | 36% | 34% | 35% |
| Two feet down, at 17 m/s | 8% or 15%: the paper's milliseconds and its percentage differ | 12% | 15% |
| Between one hind foot and the other | about 29% of a stride in slower horses | 13% | 18% to 22% |
| Between one forefoot and the other | 22% to 28% in slower horses | 19% | 18% to 23% |

The gaps stop short of the slower horses' because wider ones would put three feet down at once at 9 m/s, and then two feet would not be down for as long as was measured. The canter's gaps are still supposed: 23% and 21%, against some 32% and 27% measured.

**Muscles that do the moving.** Until 25 December a standing horse's muscles never pulled, whatever its head did, the neck had none that worked, and at the paces a whole shoulder or thigh tightened at once. Now the neck is raised by the muscles over it, lowered with those under it, and bent by those on the side it turns to. They begin before the head moves, and go slack when it hangs to graze. On the shoulder and quarters each muscle pulls in its own part of the stride, bunches along its own length, and shows its strands. The times at the paces are the published ones above; how a neck's muscles share the work, how far flesh bunches and how much of it shows are supposed. The bones are still placed first, and the muscles worked out from where they are about to go: this is not a simulation of force.

**The hump behind the saddle.** Until 26 December the back was drawn almost flat, 98% of the height of the withers at its lowest, so that the croup stood up behind it like a hump. Ten Lipizzaner stallions had backs at 94.4% and 31 mares at 96.6%, and tape on 48 Arabians and Thoroughbreds gave 153 degrees between withers, back and croup. Ours is now at about 95.5% and 158 degrees, a little flatter than the tape's. The point of the hip and the hip joint were moved back 5 cm, and the hind feet with them, so that a line dropped from the buttock passes the point of the hock and runs down the cannon, as the extension services of Missouri and Georgia say it should. The angle of the hip, which nothing was fitted to, went from 87 degrees to 94, which is the surveys' own. The hamstrings hang full behind the thigh when they are slack and run straight when the leg reaches forward; before, the buttock stood out over a hollow. Their shape is by eye.

**The back, neck and head through a stride.** `programs/horse_carry.cap` prints the lines that Dunbar and others drew on three filmed horses at 5.8 m/s.

| At the canter | Measured | Before | Now |
|---|---|---|---|
| withers rise and fall | 18 ± 5 cm | 9 | 18 |
| dock rises and falls | 20 ± 4 cm | 16 | 19 |
| ears rise and fall | 23 ± 5 cm | 19 | 29 |
| trunk, withers to dock, pitches through | 8° ± 1° | 11.5° | 9.3° |
| neck swings through | 8° ± 3° | 10° | 9° |
| head swings through | 10° ± 4° | 0°, held rigid | 10° |
| pelvis turns through (7.3 m/s, five horses, Faber and others) | 15.8° ± 1.3° | 17.7° | 15.8° |

The neck sinks from the end of the flight until the leading foreleg lands. The ears go a little further than the average measured, and the trunk pitches a little more. At the gallop the body rises and falls through about 9 cm. Pfau and others give 8.9 cm at 17 m/s and 18.5 at 7; a line between them would give more than 9 at 13 m/s, but a body that only gravity pulls down cannot go further in so short a stride if it moves as evenly as ours does. No measurement of head, neck or pelvis at a full gallop was found, so those are supposed: head and neck as at the canter, and the pelvis turning a little more, through about 18 degrees.

**Set beside films** (26 December, watched and not kept): a [Discover Magazine clip](https://www.youtube.com/watch?v=OcD1_jvhc_g) from a researchers' high-speed camera, square on to one ridden horse for most of a stride, and [track riders in slow motion](https://www.youtube.com/watch?v=c0MCefLiogM), four more horses. They were stopped at some twenty moments and measured by eye on the screen, to about five degrees; how fast they went is not given. By the length of its stride, about 5.4 m, the first went at 11 or 12 m/s.

| At a gallop | Filmed | Ours, 11 m/s |
|---|---|---|
| Tail, root of the dock to its end, below the level | 18° to 44°, 30° on the whole | 12° to 48°, 30° on the whole (four horses; `horse_tail`) |
| Neck, withers to poll, above the level | 24° to 49°, by the rider's hold | 22° to 32° |
| Withers and croup | level with each other | the same |

The tail lay 36° down before this. What it catches of the air was supposed, and is now set by these (`TAIL_AIR`). In the first film the tail swings through some 17° in a stride; ours through 25° to 30°, which may be too much.

**Legs that went into the body.** Until 25 December the folded foreleg rose through the chest at every gait: at the trot a quarter of Magpie's forearm was inside her, and at the gallop over a third of Bullet's, with his gaskin a quarter in the belly. The elbow may now rise no more than 62 mm as the leg swings, and the knee folds further instead; the stifle and hock pass round the belly. Those limits are supposed, not measured. No forearm or gaskin of the twelve now enters the barrel in sixteen moments of the walk, trot, canter or gallop, going by the middle of the limb. `programs/horse_joints.cap` lists where the joints go.

## Checks

`programs/horse_checks.cap`: 143 pass. `programs/rear_checks.cap`: 90 pass, on the back and quarters of four breeds and the twelve of the troop, and through a gallop. `programs/life_checks.cap`: 126 pass. `programs/run_checks.cap`: 96 pass. They cover the measurements above, size, growth, refusals, gait, natures, hooves that stay put on a standing horse, legs that keep out of the body, heads that do not jump, and the gut, ribs and muscles against the table above. Most of those last were made from the same figures, so they show that the figures are drawn, not that they are right; the fall of the gut is the exception. At the trot, canter and gallop a planted foot moves 1 mm at most; at the walk, 8 mm.

They also found a fault in `render/light.cap` from #1222: `Roots.of` gave sixteen times the square root of any number under 256. It is corrected here. The ship and aircraft pictures were not redrawn.

## The line at Beersheba

![Riderless Walers in line at the gallop](images/waler-line.jpg)

`programs/horse_line.cap` draws eight of the troop in line, at one steady gallop.

![A shell bursts in front of the line](images/waler-charge.jpg)

`programs/horse_charge.cap` brings the same eight on from the trot through the canter to the gallop (`animal/charge`), each going its own way over the ground with every hoof planted. A hot horse breaks into the next pace early and is ahead of the line; an easy one hangs behind. When a shell bursts, those near it throw up their heads, look round at it with the whites of their eyes showing, lose a little ground, and swerve away, the nervous further than the bold. A horse that is crowded moves over and crowds the next, so the line opens at that place and closes again within about six seconds. Nobody rides them yet.

In the checks no two come nearer than 2.8 metres, side to side, and the line is never more than 6.4 metres deep. The trot, canter and gallop are at 3.7, 6.6 and 11 m/s and follow one another within ten seconds, so that all can be seen; at Beersheba they took far longer. Those speeds, where the shells fall, how the bursts look and how far each horse swerves are supposed.

### Three lines

![Three lines at the gallop, 300 yards apart](images/waler-lines.jpg)

`programs/horse_lines.cap` puts three lines one behind another at the distance they rode, through a long lens from 22 metres up (`in_lines` in `animal/charge`). Lines two and three come on at the paces of the first. The troop has twelve horses, so the same twelve come round again, each at another moment of its stride. The air is clearer than in the other pictures, or the third line could not be seen; how clear it was is supposed. What happens to one line does not reach the next.

![The first line on the slope, two more behind it](images/waler-slope.jpg)

**The ground falls** 9 metres in 1,000, as it does over the last miles to the trenches (`beersheba_slope` in `animal/bolt`), worked out from the heights in `research/keel-maps/beersheba_ground.cap`, which are NASA's radar survey. That survey is too coarse to show small unevenness, so low swells are laid over it, 0.8 metres from top to bottom or less, and those are supposed. Each hoof is set down at the height of the ground where it lands, and the trunk follows what is under its fore and hind feet and is carried a little lower where that is steep. In the checks a planted hoof is never more than 11 mm off the ground. `Mob.over` puts any charge on such ground, and `Field.lies` draws it. A swell does not throw its shadow on the next, and a scene with a trench in it must be level.

### The trench

![The line jumps a trench](images/waler-trench.jpg)

The front and main trenches at Beersheba were jumped, and were not wired (Australian War Memorial). `programs/horse_trench.cap` puts one across the way, and each horse jumps it for itself.

- **Coming to it.** Its ears go hard forward. Over the last three seconds or so it takes its strides a little shorter or longer, never by more than 13 in the hundred, so that its hind feet leave from the place it wants: 1.4 to 2 metres short of the edge. A nervous horse checks, takes off further back and hangs over it longer.
- **Taking off.** It sinks and gathers, its forefeet leave, and the hind feet come down close together and drive it up.
- **In the air.** For 0.4 to 0.5 seconds no foot is down, and nothing holds it: its body follows the arc of a thing falling, and turns at one rate from forehand up to forehand down. The forelegs stay folded and then reach; the hind legs trail and are then drawn up under it. The neck goes out and down.
- **Landing.** One forefoot, then the other, the head coming up; then the hind feet, and it gallops on.

The ground has a real hole in it: walls, a broken edge, its own shadow, and the earth thrown up along both sides (`Cut` in `render/land`). In the checks every hoof is held against that ground as it is drawn and clears it by at least 10 centimetres. `programs/horse_jump.cap` lists the jumps in figures.

That the forefeet land one after the other and the hind feet after them, and that over water a horse's arc is flat, are published (Wikipedia, *Jumping (horse)*; St George and others 2021). The trench is one of the main ones: 4 feet wide and 8 deep, which is Allenby's despatch; the Wikipedia article that quotes it also gives 10 deep. (Until 25 December it was guessed, 1.5 metres wide and 1.45 deep.) Those in front of it were shallow, and no size for them was found. Supposed are the banks, how high the body rises, how much it tips, and how the legs fold.

| | |
|---|---|
| Five yards from horse to horse | historynet.com; City of Parramatta says 5 metres |
| Three lines, 300 yards apart; about 800 men | historynet.com. Wikipedia says 300 to 500 yards. `programs/horse_lines.cap` draws all three, 300 apart, as many to a line as it is told up to 40 |
| 4.30 pm, 31 October 1917 | 12th Light Horse Regiment's report, Australian War Memorial |
| Sun 4 degrees up, bearing 251 | Worked out for 31.24 N 34.79 E, taking clocks as two hours ahead of Greenwich |
| Riding north-west | The attack came from the south-east (Australian War Memorial) |
| 11 m/s | Supposed. No recorded speed was found |
| Ground that falls 9 in 1,000 | NASA's radar heights; "a long, slight slope which was bare of cover" (lighthorse.org.au). The other pictures of the charge are on level ground |
| Thin cloud, and the small unevenness | Supposed |

### The sound of their hooves

`programs/hoofbeats.cap` works out what somebody hears who stands in the way of eight riderless horses, from the first hoof to the last, in two ears
(`lib/animal/hoofbeat.cap`). Nothing is recorded, and nothing is shaped by ear.

    . research/keel-twin/sources.sh          # after make native; or build everything with check.sh
    research/keel-twin/programs/hoofbeats.sh research/keel-twin/build/hoofbeats 0 12500 charge.wav       # 0 firm loess, 1 loess trodden to dust

1. **The hoof stops.** 1.1 kg comes down at the measured speed for the horse's pace and is brought up as hard as was measured: 98 times gravity on dust, and on firm ground 167, the hardest there was.
2. **The leg carries.** Between them the four legs hold up the horse's weight over each stride, for as long as the picture's own feet are down.
3. **The ground moves the air.** The push shakes the ground round about as well as under the hoof. For deep, even, springy ground the answer is exact (Lamb, 1904). Counting only
   the patch under the hoof, as `keel-physics` does, came out 12 to 23 decibels too quiet.
4. **It makes a hole.** What sinks into the ground is no longer in the air, and air closes in behind it. This is most of the thud, some 25 times what the springing of the ground gives, and it was
   missing at first (`animal/crush`). Firm ground is uneven, so the sole goes down in some 90 patches one after another, and not smoothly. That is the clap: it raised what lies above 1,000 a second by some 6 to 10 decibels.
5. **The ground breaks.** Clods of 3 to 24 mm knock on one another and on the shoe. How long a knock lasts, and so its pitch, comes from their size and from how stiff the ground is, which was measured.
   This is the crunch. Dust has hardly any. The toe digs more out as it pushes off, and one clod in twenty is thrown up and patters down after the hoof has gone.
6. **The shoe knocks.** It is a steel bar held on horn that gives, so it has notes, the lowest at 938 a second. The horn and the ground swallow them within a few thousandths of a second: no bell on earth.
7. **The horse breathes**, once to each stride, out as its forefeet land: 70 litres a second through its nostrils (`animal/breath`).
8. **It travels.** Each hoof is heard from where it falls, later and fainter the further off, and at each ear apart.

| | Measured | Supposed |
|---|---|---|
| Hoof | speed it lands at, how hard it stops (on turf and artificial track), weight | the shape of the blow; that dry loess stops it as the hardest turf did, which is probably too gentle, and dust as the mean |
| Leg | how much of the weight is on the forelegs at the gallop | the same at the trot and canter |
| Ground | firm loess at Beersheba: density, speed of its waves | how far it gives sideways; everything about the dust |
| Hole and clods | | that half the ground under a hoof packs down; that firm ground is uneven by 2 mm in patches of 12; the sizes of clods, how many, how often each knocks, and how many are thrown |
| Shoe | the weight of a steel shoe, how far horn gives and how much it swallows | its breadth and thickness, and how much of it touches the ground |
| Breath | litres a second, one to a stride, out while the forelegs carry | how wide the airway is where it is narrowest, and that 4 parts in 100 of the pressure there turns to noise |

At the loudest second it comes to 77 decibels on firm ground. **No real hoofbeat has been compared with it yet.** There are no stones, no harness and no echo. Most of the thud is below 500 vibrations a second, which a phone's speaker plays badly: use headphones.

## Known faults

- It is not a photograph. Close to, the coat is smoother than hair, the ears and eyelids are simple, and there is no sweat, foam or tack.
- The shapes of the muscles, and all the veins and creases, are from general knowledge and by eye. They have been set beside photographs by eye, and not measured against a particular horse.
- Horses do not stumble, fall, get hit or refuse. A bolting horse and the line in the charge change gait and steer; others keep one pace on a straight line. The ground at the trench is level, and nobody is in it.
- To graze, a horse sets one forefoot forward and the other back, which lets its shoulders down, and bends its neck to the ground: four seconds down and nearly five up, which is supposed and not timed from a horse. A horse finishes grazing before it does its trick. No grass is pulled, and the horse does not step on as it goes.
- Manes, forelocks and tails are moved through time from a trot upwards (`animal/stream`). Each is some hundreds of hanks that do not stretch, pulled by their weight, by the air across them and by the neck or dock they grow on, and thousands of strands are drawn between those. Known: the hair is 75 to 280 thousandths of a mm thick (Yang and others, tail of an Arabian), its modulus 2.3 GPa (Kasapi and Gosline 1999), a horse's tail with its hair about 1.4 m long (Matherne and others 2018), and hair grows on the top and sides of the dock and not beneath. Checked by hand: one hair by itself streams 6 degrees below level at 13 m/s, and here 7. Supposed: how much air a hank of mane catches for its weight (a tail's is set by films, above), how rough the air is behind a horse, how hard hanks hold one another back, and how high the dock is carried. No published measurement of a galloping horse's tail was found; the films were measured by eye.
- Standing and walking, hair still settles to a shape at each moment, so it does not swing on after a stop, and it changes at once from the one way to the other as a walk becomes a trot. While the shutter is open it goes with the neck or trunk, not by itself. It is kept out of the horse, but not out of the reins, the saddle or the rider.
- The dust is made to look right and is not calculated.
- A portrait takes about 14 seconds on one core. Horses far off are now built of pieces no finer than the picture can show, so 108 in three lines take about a minute. Still far too slow for 800 moving.
- Shroud saves no picture of more than four megabytes before packing, so none here can be wider than 1364 at 16 to 9.
- The repository's full suite was not run.

## Sources

- Needs, read on 25 December as extracts and not in full: water a day, load, and hours without it, awm.gov.au/encyclopedia/horses; swallows, Colin, as given in *Stable Management and Exercise*; chews, *Animals* 15 (2025) 2273 and the EquiWatch study; dung, horseandhound.co.uk and ranvet.com.au; flies, Christensen and others, *Appl. Anim. Behav. Sci.* (2022), and the University of Minnesota's trial of fly protectants (2018); heat, New Mexico State University B-711, thehorse.com, and *Fluid and electrolyte balance in endurance horses*, PubMed 9561693.
- Jumping, read on 25 December as extracts and not in full: a 4.5 metre water jump at 7.6 m/s, Clayton, Colborne and Burns (1996); arcs over three kinds of fence, St George and others (2021), clok.uclan.ac.uk/38333; the trenches, awmlondon.gov.au/battles/beersheba and awm.gov.au/articles/encyclopedia/beersheba; their size and how far apart the lines were, en.wikipedia.org/wiki/Battle_of_Beersheba_(1917), and the slope, lighthorse.org.au, as page summaries.
- Hooves, read on 25 December as page summaries: landing speed, Reiser, Peterson, Kawcak and McIlwraith (2005), scholars.uky.edu; weight, Arabian, Lanovaz and Clayton (2001), madbarn.com; how hard they stop, Horan and others, rvc-repository.worktribe.com/OutputFile/1633820; shod weight, stacks.cdc.gov/view/cdc/199205; pushes, *J. Exp. Biol.* 222 (2019) jeb204107 and 209 (2006) 4389; the ground at Beersheba, *Solid Earth* 10 (2019) 379, supplement, page 14.
Read on 24 December 2026, some through search extracts and page summaries.

- Strides a second up to the canter: Minetti and others, *J. Exp. Biol.* 202 (1999) 2329. Feet and strides a second at the gallop: Witte and others, *J. Exp. Biol.* 209 (2006) 4389.
- Gaps between the feet of a pair, read on 26 December: Robilliard and others, *J. Exp. Biol.* 210 (2007) 187; Hildebrand, *J. Mammal.* 58 (1977) 131, as a page summary.
- The back and quarters, and the back, neck and head through a stride, read on 26 December as page summaries or abstracts: height of the back, 41 Lipizzaners, *Biotechnology in Animal Husbandry* 32 (2016) 219; angle of the back, dergipark.org.tr article 3277545; the plumb line, extension.missouri.edu G2837 and fieldreport.caes.uga.edu B1400; Dunbar and others, *J. Exp. Biol.* 211 (2008) 3889, PMC2768006; Faber and others, *Equine Vet. J. Suppl.* 33 (2001) 145, doi.org/10.1111/j.2042-3306.2001.tb05378.x; Pfau, Witte and Wilson (2006), as quoted in PMC9197309.
- Growth: ker.com (Kentucky Equine Research) and horses.extension.org. Height at birth is supposed.
- Girth, length and weight of 62 Arabians and 138 draught horses: extension.umn.edu.
- Bone lengths, joint angles, body: 50 Arabian and 50 Thoroughbred racehorses, dergipark.org.tr article 3277545.
- Elbow and breastbone heights, widths, girths of the leg: 17 sport horses, *R. Bras. Zootec.*, scielo.br. Leg girths: 168 Arabians, revistas.usp.br/bjvras article 223460.
- Bodies and heads: 48 horses, *Arch. Anim. Breed.* 68 (2025) 253. Bones: 35 horses, PMC4019204.
- Foals: warmbloods at one week, Virginia Tech thesis, vtechworks.lib.vt.edu.
- Breed heights and weights: beside each breed in `lib/animal/breed.cap`.
- Hair: Cabral and Leedom (1993); Kajiya and Kay (1989).
- Behaviour: rspca.org.uk, *Understanding your horse's body language*; ethograms in *BMC Zool.* 7 (2022), s40850-022-00130-z, and *Animals* 11 (2021) 3214.
- Belly, ribs and muscles at work: beside each in the table above, and in `lib/animal/soft.cap`. Read on 25 December, two of the papers only as abstracts or extracts.
- Depth of the head: 12 horses, *Animals* 10 (2020) 1002, PMC7341236.
