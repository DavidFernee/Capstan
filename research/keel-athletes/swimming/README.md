# Keel swimming: front crawl

**Status:** research prototype. Not a supported contract, not medical, and not coaching.

![Seen from the side of the pool](images/poolside.jpg)

*Both swimmers are invented.*

Somebody swims because the water pushes on them. `lib/crawl.cap` says how a stroke is made: where the arms point, when the legs beat, when the head turns to breathe.
`lib/swum.cap` poses the body's own bones 200 times a second, asks how fast and which way each piece of arm, hand, leg, foot and trunk is really going, and adds up what the
water does to it. How fast they go, how high they lie, how the body tips, and how their speed comes and goes within a stroke are what those pushes come to. How many strokes
they take a minute is not chosen either: the arms go round as fast as the pulling muscles of that one person can work against that water.

```java
Able p=swimmer_of(Grown.Woman,1740,62,23,4000,16,0);      // 1740 mm, 62 kg, aged 23, 4000 hours in the water, 16 per cent fat
Swum w=swum(p,technique_of(p,flat_out()),flat_out());
w.settles();                                              // swims until one stroke is like the last
f_to(w.speed(),1000);                                     // mm a second; w.rate(), w.each_stroke(), w.hand_deep, w.arm_push, w.lungs
w.step();                                                 // 1/200 s more
Athlete a=in_the_water(0,paints());a.placed=w.lay(rigged(a.b,nearest_doable(a.b,w.c.at(w.phase))),0,TOP_);      // a picture of that very moment
```

`programs/trial WHO EFFORT` prints what a swim comes to, `programs/swims WHO PHASE VIEW ROUGH SAMPLES WIDE` takes the pictures, and `programs/swim_checks PART` (0 to 5) holds it to the figures below.

![Under water](images/under-water.jpg)

`lib/pool.cap` is a 50 m pool with a camera that sees into the water and out of it: what is seen through the surface is bent and what is mirrored in it is weighed by Fresnel's
law, from below a slant look finds a perfect mirror, water takes red out of light first, and the bright net of sun on things under water comes from the same ripples that bend the view.

## What was set and what came out

Two numbers were fitted, both to one group: the ten men of McCabe and others (2015), swimming 25 m as fast as they could. They are how hard a kilogram of pulling muscle
turns the shoulder, and how much more an arm, hand or foot that is speeding up and turning feels than a steady one (half as much again). How fast the toes go was set so that they travel about
as far as was measured. How fast the arm would go against nothing is by eye. Drag comes from towing tests, and how much of it is the bow wave from another study; neither is fitted.

| | Measured | Ours | |
|---|---|---|---|
| Those men, flat out | 1.77 m/s breathing, 1.82 not | 1.79 | fitted |
| Strokes a minute | 54.6 and 55.2 | 55.0 | fitted |
| Metres a stroke | 1.96 and 1.98 | 1.95 | fitted |
| How deep the hand goes | 0.63 to 0.67 m | 0.71 | came out, a little deep |
| How much the hips' speed comes and goes | 7.3 per cent, give or take 1.3 | 6.3 | came out |
| Elbow at its most bent | 105 degrees, 111 breathing | 104 | set |
| Toes, up and down, at a distance pace | 0.30 and 0.36 m at 1.41 and 1.50 m/s | 0.38 at 1.45 | set; at the large end |
| A woman of 1.63 m | 1.43 m/s, 1.76 m a stroke, but those women were about 15 | 1.57, 1.67 | came out |
| A man of 1.79 m | 1.70 m/s | 1.77 | came out, 4 per cent fast |
| What the kick adds | 16.9 to 18.5 per cent | 9.4 | came out, too little |
| Pull on a rope, tied to a wall, 1.89 m | 187 N, give or take 13 | 220 | came out, a sixth too strong |
| How much longer each stroke is when slower | 7 per cent at nine tenths of top speed, 11 at eight, 9 at seven | 6 at 0.87, 4 at 0.80, 2 at 0.70 | came out; right way, too little |
| How hard floating turns the legs up and the head down | 22 N m at nearly a sprint, 9 to 14 over 200 m | 17 | came out |
| A man of 1.79 m at 1.5 to 1.6 m/s | 2.25 m a stroke | 1.98 | **wrong**: too short |

Every joint is watched all round the stroke by `lib/possible`: none goes past where it stops or faster than anybody's has been measured to, and no limb goes through another. That found a head turned to breathe too fast
to be true, and it now starts sooner. Every swimmer is drawn through `lib/doable`.

A woman who has swum for only twenty hours goes 1.11 m/s flat out, though she is taller than the woman above.

## What is not here

- The bow wave holds a swimmer back, by a rule, but the surface stays flat: no wake or splash is worked out. The white water in the pictures is laid on where hands and feet break the surface, and there are no bubbles.
- The trunk rolls because the stroke says so, not because the water turns it. Both arms do the same thing half a stroke apart; real swimmers favour a side.
- Set by eye: how far the hips roll, when the head turns, how deep a breath is, the beginner's wasted hand, bare toes, the swimming cap and the ripples.
- How the kick is shared between hip and knee is taken from a study of a different kick, with both legs together under water, because we found no figures for this one.
- Only front crawl. No starts, turns, or other strokes yet.

## Sources

Found on the web unless it says otherwise. Papers marked "not read in full" were seen only as abstracts, or as a summary of the page.

| What | From |
|---|---|
| Speed, stroke, elbow, hand and roll of ten men | [McCabe and others 2015](https://www.pure.ed.ac.uk/ws/files/21759131/McCabe_et_al_2015_accepted_version.pdf) |
| How far the toes travel in a six-beat kick: 0.30 m (seven sprinters) and 0.35 to 0.36 (eight distance men) | [McCabe and Sanders 2012](https://doi.org/10.1080/02640414.2012.660186), found through PubMed; numbers from a summary of the authors' copy |
| Pull on a rope, and drag when towed at 1.0 to 2.2 m/s | [14 men, 1.89 m](https://pmc.ncbi.nlm.nih.gov/articles/PMC10915618) |
| Drag and pull of men and women | [PMC10170550](https://pmc.ncbi.nlm.nih.gov/articles/PMC10170550) |
| Speed and strokes of the men and women of about 15 | [2022](https://www.frontiersin.org/articles/10.3389/fphys.2022.876838) |
| One group of men at four paces | [PMC7804020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7804020) |
| How the speed comes and goes, trained and beginners | [PMC4327381](https://pmc.ncbi.nlm.nih.gov/articles/PMC4327381/) |
| Speed of the hand | [PMC11768475](https://pmc.ncbi.nlm.nih.gov/articles/PMC11768475) |
| Push of the water on a hand at each angle | [PMC3638706](https://pmc.ncbi.nlm.nih.gov/articles/PMC3638706) |
| A hand that turns and speeds up feels more than a steady one | [Takagi 2023](https://doi.org/10.1080/14763141.2021.1959946) (not read in full), found through PubMed |
| What the kick adds | [Homoto 2024](https://doi.org/10.1080/14763141.2024.2424386) (not read in full), found through PubMed |
| How the pull lengthens from a long swim to a sprint | [Chollet 2000](https://doi.org/10.1055/s-2000-8855) (not read in full), found through PubMed |
| The bow wave: 12.1 per cent of all that held eight swimmers back at 1.89 m/s | [Wave drag in front crawl swimming](https://ojs.ub.uni-konstanz.de/cpa/article/view/684) |
| How floating turns the body | [Yanai 2001](https://doi.org/10.1016/s0021-9290%2800%2900186-x) and [Psycharakis and Yanai 2018](https://doi.org/10.1080/02640414.2018.1436188) (neither read in full), found through PubMed |
| How much of a stroke is pull and push, and how long each stroke is, from seven tenths of top speed to all of it: twenty men in a flume | [Schnitzler, Seifert and Button 2021](https://doi.org/10.3389/fspor.2021.618990) |
| Hip and knee in a kick, both legs together | [Yamakawa and others 2022](https://doi.org/10.3389/fspor.2022.829618) |
| Weight of each part of a body | Winter, *Biomechanics and Motor Control of Human Movement* |
| Colour of deep water | Pope and Fry 1997, *Applied Optics* 36 |
