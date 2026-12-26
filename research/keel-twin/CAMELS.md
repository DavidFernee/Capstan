# Camels

**Status:** experimental prototype, on #1349. Saddled, but without riders. Not veterinary, and no vet has seen it.

![A string of five at the walk](images/camel-march.jpg)

A camel is made by saying what kind it is, how old, and how high at the withers when grown:

```
match(camel(CamelKind.Bikaner, years(9), millimetres(1830))) {
    case Calved(c)  { Stance s = c.posed(c.goes(millimetres_a_second(1340)), phase);   Stance d = c.barracked(1000); }
    case Unfit(why) { println(why); }       // "a Bikaner camel of 230 cm is outside the kind: 174 to 196 cm"
}
```

- **Kind:** Bikaner, Egyptian (a lighter riding camel), Majaheem, and Bactrian, with two humps.
- **Age:** from birth to 50 years. A calf is long in the leg, short in the neck, and has almost no hump.
- **Fat:** `c.fat`, 0 to 1000, is how full the hump is.

![Bikaner, Majaheem, Bactrian, and a Bikaner calf of one month](images/camel-kinds.jpg)

## Libraries

| File | What it does |
|---|---|
| `camel/kind` | Kinds with published heights and weights, growth by age, coats |
| `camel/pace` | Walk, pace and gallop: which foot is down, and when, at any speed |
| `camel/camel` | The constructor; a skeleton posed for any stride, or any part of the way down to the ground |
| `camel/hide` | Muscle, humps, pads and skin; the coat, and the long hair |
| `camel/thirst` | Water, heat, the fat in the hump, and how each shows |
| `camel/measure` | A tape put round a camel as it is drawn |
| `camel/saddle` | The Imperial Camel Corps' saddle, five days' load and bridle, fitted to a dromedary |
| `camel/string` | Camels in company, roped head to tail or lying in camp; and what each does with its head |

From the horses it takes the flesh, the hair, the ground and the light (`animal/flesh`, `animal/hair`, `render/land`) as they stand. Nothing in them is changed.

**For riders:** `CamelTack.seat` and `feet` give where a trooper sits and where his ankles cross on the apron, in any pose, lying down included. `CamelString.seats` has the seats of a whole string. Without a saddle, `Stance.saddle` and `Stance.rope` give the seat and the head rope.

## Saddle and load

![The Camel Corps on the march](images/camel-corps.jpg)

```
match(camel_saddled(portrait, camel, stance, full_load(), roots)) {     // or bare_tree()
    case Fitted(k)  { P3 seat = k.seat; }
    case NoFit(why) { println(why); }        // a Bactrian, or a camel under four years
}
```

The camel is measured first, and the tree is cut to it: as wide as its back, and high enough to stand clear of the hump. It is stiff, and moves with the trunk as one piece.

![Tree, seat, blankets, millet, saddlebag and apron](images/camel-saddle.jpg)

| Part | From |
|---|---|
| Wooden tree of two A frames with metal plates; side panels on padded canvas; curved wooden seat, open down the middle; padded seat in brown leather; two canvas saddlebags; canvas water bag; leather apron; yellow webbing girth and breast band | Australian War Memorial C2136397, supplied by the Army in Egypt in 1936 to stand for the Corps |
| A peg before and behind, with a bag of millet hung level on one side and water on the other; four folded blankets for a seat; the rider's feet on the apron | Trooper John Robertson, 16th (New Zealand) Company, on nzhistory.govt.nz |
| Water tank of nine gallons, riveted, with a brass cap | Australian War Memorial C116032. The 1936 saddle's holds eighteen; the smaller is drawn |
| Bridle: felt-lined nosepiece, brass rings and buckle, brass chain, plaited rein | Australian War Memorial C278520 |

![In camp](images/camel-corps-camp.jpg)

**By eye:** every size but what the tank holds, all colours, where each bag hangs along the side, and the age of four years. The rider's rubber ground-sheet is left out. So is a rifle, because no account of where it hung was found.

`programs/camel_corps.cap` draws one; `camel_march` with REST 2 or 3 draws five, marching or in camp.

## Humps

![Full and spent: a dromedary above, a Bactrian below](images/camel-humps.jpg)

The hump is fat on a straight back, not a bend in it. A dromedary's melts as the fat is spent; a Bactrian's lean over and fall to the side (Faye and others, 2025).

The first ones were wrong. The dromedary's rose too steeply, like something set on the back, and the Bactrian's stood 27 and 20 cm where a survey gives 46 and 30 for males. David asked, and they were measured and redrawn.

| Height above the back, full, mm | Here | Published |
|---|---|---|
| Dromedary, top above the ground, at 1.83 m | 2,112 | about 2,130 (2.15 m where the withers are 1.85) |
| Bactrian, front | 389 | 381 in females, 457 in males, in Ladakh |
| Bactrian, hind | 283 | 267 in females, 305 in males |

Where a hump stands along the back, how wide it is, and its slope are by eye. So is how far a Bactrian's leans. That survey also gives 1.22 m between a male's humps, and 1.82 m between a female's, without saying in what line. Ours are about half a metre apart from top to top, and do not settle it.

## Measurements

cm and kg, taken from what is drawn, at the places where surveys put their tapes.

| | Withers | Girth | Neck, long | Neck, round | Head | Body | Weight drawn | Published |
|---|---|---|---|---|---|---|---|---|
| Bikaner, 9 years | 183 | 202 | 117 | 68 | 48 | 144 | 484 | 586 |
| *four Indian breeds* | *176 to 190* | *185 to 214* | | | | | *553 to 599* | |
| *Algerian Steppe camels* | *185* | | *117* | *66* | *48* | *152* | | |
| Egyptian, 9 years | 177 | 190 | 115 | 64 | 47 | 137 | 399 | 470 (supposed) |
| Majaheem, 9 years | 201 | 220 | 131 | 77 | 53 | 157 | 639 | 700 or more |
| Bactrian, 9 years | 184 | 212 | 114 | 91 | 47 | 140 | 508 | 601 |
| *477 in Kazakhstan, 5 to 10 years* | *181* | *212* | *110* | *88* | *46* | *136* | | |
| Bikaner, newborn | 109 | 83 | 55 | 33 | 30 | 60 | 40 | 35 |
| Bikaner, 6 months | 146 | 144 | 85 | 50 | 41 | 103 | 174 | 175 |

- **They are too light, by 9 to 17%, and it is not explained.** The girths and heights agree with the surveys, and the weight of the drawn body agrees within 8% with the usual weigh-tape rule for camels (50 x height x girth x girth over the hump, in metres). But that rule, given the surveys' own girths, does not reach the published weights unless the belly is much larger than ours. The heights and the weights come from different animals.
- **No survey of Egyptian camels was found.** Only that they were lighter than the Bikaner.
- **Of the bones,** only the cannon is surveyed: 350 mm in dromedaries and 323 in Bactrians. The other lengths are from general knowledge.

## Paces

![A walk, a pace, a gallop, and a Bactrian walking](images/camel-paces.jpg)

A camel does not trot. It walks with each forefoot close behind the hind foot of its own side, and when it hurries it paces, both legs of a side together.

| | Here | From |
|---|---|---|
| 4.8 km/h | a walk | The Imperial Camel Corps' reckoning, nzhistory.govt.nz |
| 9.5 km/h | a pace | The same. They called it a trot |
| Walk gives way to pace | Froude number 0.44 | Near one half (Alexander and Jayes, as given by Pfau and others). Lowered so that the Corps' faster rate is a pace |
| On two legs of one side, at a walk | nearly half the stride | "For much of each stride" (Dagg, 1974) |
| Hind print before the fore print | about half a metre | "Well in front" (Pfau) |

**Supposed:** the length of the stride, which comes from a rule for all animals and, above a slow pace, from horses, because no measured camel's stride was found; the order of the feet at a gallop; and the speed at which pacing becomes galloping.

From 0.8 to 14 m/s a planted foot moves no more than 1 mm, every leg reaches its foot, and no bone changes its length by more than 3 mm.

## The sound of their feet

There is hardly any, by this sum (`lib/camel/tread.cap`). Eight dromedaries, walking over a pressure plate, came down with no blow at all, which is put down to the fat pad in the foot;
the push came on late. For a camel at the Corps' walk on dust, two metres off, that moves the air by 5 thousandths of a pascal, nearly all of it far too slowly to hear. What is left is
0.2 thousandths, at pitches where an ear needs hundreds of times more. The foot also sinks, and air closes in
behind it: for a pad of 0.03 m2 that goes down 10 mm in a tenth of a second (both supposed) that is another 14 thousandths, just as slow. A galloping hoof from as far gives over 1,000.

So no sound file is made of it. **Supposed:** that the push grows and dies smoothly, and the figures of the dust. **Not here:** the rub of the pad on sand, harness, load and voice, which are
what would be heard. No real camel has been compared.

## Lying down

![Going down: knees, then hocks, then the breast](images/camel-down.jpg)

The knees fold first, and the camel tips 30 degrees forward. Then the hind legs fold under, and it settles level on the pad beneath its breast. Getting up is the same backwards. `c.barracked(0 to 1000)` is any moment of it. The order is from general knowledge, and how long each part takes is supposed. The troopers' word for it was *barrack*.

![Five in camp](images/camel-rest.jpg)

Lying or standing it chews the cud, its jaw going to one side and the other, looks about, blinks and flicks an ear. How often is supposed.

## Water and heat

A camel that is short of water lets itself grow hot by day instead of sweating, and gives the heat back to the night.

| Nineteen days without water, 42 degrees by day and 22 by night | Here | Six dromedaries |
|---|---|---|
| Weight lost | 23.5% | 23.4% (19.9 to 28.0) |
| Coolest and hottest of the day, watered | 35.5 and 37.8 | 35.4 and 37.8 |
| The same, dry | 35.2 and 39.2 | 35.4 and 39.2 |
| Drunk in ten minutes | 69 litres | 53 to 61 |

The rates in the model were chosen to give these figures, so that they agree proves little. What was not fitted is the next one: five days' patrol in the autumn of 1917, under 145 kg and without water, costs it 12% of its weight, about half of what it can lose. The Corps reckoned on five days.

`programs/camel_day.cap` tells both. Its patrol nights reach 34.0 degrees, which is a floor put in the model and not an answer from it.

## Head

![A Bikaner](images/camel-head.jpg)

Slit nostrils that can shut, a split and hanging upper lip, a shelf over the eye, and double lashes. All by eye. A Bactrian's hair is as long at each part as was measured (hump 132 mm, neck 104, shoulder 84, side 54, thigh 31).

## Known faults

- It is not a photograph. The coat is smoother than hair close to, the muzzle is simple, and the dark eye shows no detail.
- They have not been set beside photographs. None could be looked at here.
- Speed is steady and the way straight and level: they do not start, stop, turn, take fright or graze. The horses do, and those parts have not been carried over.
- The horses' sinews, veins and moving muscles have not been carried over. Nor has motion blur.
- No riders. Nothing on the saddle swings, and it does not sink under a load. The brass lever arms of the bridle are drawn as rings only. No saddler or historian has looked at it.
- The coats' names and colours are by eye. An old camel looks like one in its prime.
- A Bactrian and four dromedaries walk in one string only to show them together.
- About 20 seconds a portrait on one core. Native x86-64 only: the C back end and the repository's full suite were not run.
- Not for the care of a living camel.

## Checks

`programs/camel_checks.cap`: 125 pass, and is part of `check.sh`. `programs/camel_report.cap` prints the table of measurements, and `programs/camel_joints.cap` where the joints go.

Of these, 44 are of the saddle: on three kinds of dromedary with the hump nearly spent and nearly full, and couched, half way down, at a pace and at a gallop. None of about 28,000 corners of saddle and load is more than 3 mm inside the camel; of the bridle and rein, at most 19 in 4,018, at a pace. The tree stands 26 mm or more clear of the hump, nothing hangs into the ground, and through a gallop the seat shifts 1 mm on the back.

## Sources

- Feet: *Biomechanical insights into the role of foot pads during locomotion in camelid species*, doi 10.1038/s41598-020-60795-9, read on 25 December as a page summary.
Read on 25 December 2026, most as extracts or page summaries and not in full.

- Bactrians: 477 measured in Kazakhstan, Faye and others, *Animals* 15 (2025) 3157. Weight: Nurseitova and others (2015). Humps, ears, pads: *Emirates J. Food Agric.*, ejfa.me article 995 (Ladakh), 88 males and 12 females. Hair: vin.com 9979237.
- Dromedaries: Steppe and Sahraoui camels, *Trop. Anim. Health Prod.* (2020), s11250-020-02204-x. Four Indian breeds, ten females of each, scribd.com 436545493; their leg from the ground is taken as the withers. Weight and growth of Indian camels, *Indian J. Anim. Sci.*, epubs.icar.org.in 2794. Majaheem, *Front. Anim. Sci.* 4 (2023) 1270230.
- Height at the hump: Wikipedia, *Camel* and *Bactrian camel*, and animaldiversity.org.
- Calves: Tülü crossbreds, Koç and Çağlı (2025), agrifoodscience.com 6770.
- Cannon bones: Martini and others (2018), as tabulated in sedici.unlp.edu.ar 136763.
- Gait: Dagg, *J. Zool.* 174 (1974), abstract; Pfau and others, *J. Zool.* 283 (2011) 193. Galloping horses: Witte and others, *J. Exp. Biol.* 209 (2006) 4389. The rule for the length of a stride (Alexander and Jayes, 1983) is given from memory.
- Heat and water: *Physiol. Rep.* 2 (2014) e12151.
- The weigh-tape rule: Yagil (1994), as given in the Ladakh paper.
- The Imperial Camel Corps: nzhistory.govt.nz (*Camel, full marching order*; *Camels and cameliers*) and awm.gov.au (C2136397, C278520, C116032), as page summaries. No picture of a real saddle could be looked at here.
