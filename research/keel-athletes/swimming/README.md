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

`programs/trial WHO EFFORT` prints what a swim comes to, `programs/swims WHO PHASE VIEW ROUGH SAMPLES WIDE DRILL` takes the pictures, and `programs/swim_checks PART` (0 to 9) holds it to the figures below.
`web/make.sh OUT` makes a page that plays in a browser: a woman and a man dive, swim and turn, seen from the poolside, under water or above, with the water worked out here and drawn there, and another woman and man swim off Whitehaven Beach.

![Under water](images/under-water.jpg)

`lib/pool.cap` is a 50 m pool with a camera that sees into the water and out of it: what is seen through the surface is bent and what is mirrored in it is weighed by Fresnel's
law, from below a slant look finds a perfect mirror, water takes red out of light first, and the bright net of sun on things under water comes from the same ripples that bend the view.

## What was set and what came out

Two numbers were fitted, both to one group: the ten men of McCabe and others (2015), swimming 25 m as fast as they could. They are how hard a kilogram of pulling muscle
turns the shoulder, and how much more an arm, hand or foot that is speeding up and turning feels than a steady one (2.1 times). How fast the toes go was set so that they travel about
as far as was measured. How fast the arm would go against nothing is by eye. Drag comes from towing tests, and how much of it is the bow wave from another study; neither is fitted.

| | Measured | Ours | |
|---|---|---|---|
| Those men, flat out | 1.77 m/s breathing, 1.82 not | 1.83 | fitted, a little fast |
| Strokes a minute | 54.6 and 55.2 | 56.1 | fitted |
| Metres a stroke | 1.96 and 1.98 | 1.96 | fitted |
| How deep the hand goes | 0.63 to 0.67 m | 0.67 | set |
| How much the hips' speed comes and goes | 7.3 per cent, give or take 1.3 | 5.6 | came out, a little too even |
| Elbow at its most bent | 105 degrees, 111 breathing | 95 | set; ten degrees too bent |
| Toes, up and down, at a distance pace | 0.30 and 0.36 m at 1.41 and 1.50 m/s | 0.34 at 1.49 | set |
| A woman of 1.63 m | 1.43 m/s, 1.76 m a stroke, but those women were about 15 | 1.62, 1.68 | came out |
| A man of 1.79 m | 1.70 m/s | 1.81 | came out, 6 per cent fast |
| What the kick adds | 16.9 to 18.5 per cent at the same stroke rate; from nothing to 11 in another study | 13.6 | came out |
| Pull on a rope, tied to a wall, 1.89 m | 187 N, give or take 13 | 228 | came out, **a fifth too strong** |
| How much longer each stroke is when slower | 7 per cent at nine tenths of top speed, 11 at eight, 9 at seven | 5 at 0.87, 4 at 0.82, 3 at 0.75 | came out; right way, too little |
| How hard floating turns the legs up and the head down | 22 N m at nearly a sprint, 9 to 14 over 200 m | 15 | came out |
| A man of 1.79 m at 1.5 to 1.6 m/s | 2.25 m a stroke | 1.98 | **wrong**: too short |

Every joint is watched all round the stroke by `lib/possible`: none goes past where it stops or faster than anybody's has been measured to, and no limb goes through another. That found a head turned to breathe too fast
to be true, and it now starts sooner. Every swimmer is drawn through `lib/doable`.

A woman who has swum for only twenty hours goes 1.18 m/s flat out, though she is taller than the woman above.

## The training set

Swimmers practise the stroke in parts, and `c.drills(...)` with `practised` does the same here. Each part leaves something out that hid what was wrong with the rest.

| | Measured | Ours |
|---|---|---|
| Kickboard, legs flat out, fast men | 1.26 m/s, give or take 0.09 | 1.18 |
| What the legs' push is worth when pulled along at 1.27 m/s | 54 W, give or take 8 | 54 |
| Kickboard, somebody new (measured: men racing at a lower level) | 0.59 and 0.66 m/s | 0.68 |
| Pull buoy, arms alone, a man of 1.85 m | 1.57 m/s, give or take 0.08 | 1.48 |
| Catch-up, and one arm | slower than the whole stroke, all thirteen swimmers | 1.38 and 1.41 m/s against 1.83 |
| A breath every third arm, so to each side | breathing cost no length of stroke, six men | 997 thousandths of the speed |

What it turned up, and what was mended:

- **Kickboard.** The legs alone hardly moved anybody. A foot had been a flat board. It is a wedge, whose top slopes back when it goes down, and water swept along a leg is thrown off the toes.
- **Pull buoy.** Without a kick to hide it, the hand slapped down in front and ripped up at the hip, and stood the swimmer on their feet. The hand now slides in, presses back and lets go, all along a new path.
- **Easy lengths.** At an easy pace the hand going forward brushed the water. It goes higher.
- **Breathing to each side.** The trunk jumped 22 mm as a breath ended, and the thighs twisted faster than hips can. The extra roll now comes and goes with the breath, and the legs roll with the hips.
- **Catch-up.** The shoulders rolled at the wrong time for an arm that waits, and turned it past where a shoulder stops. They now roll with whichever arm is stroking.

At 2.0 m/s the legs still push four times as hard as was measured (32 N against 8.5). Something that spoils a kick at speed is missing.

## Dive, push-off and tumble turn

`lib/walls.cap` pushes a swimmer off a wall or a block with their own legs, lets them fly by gravity, and glides, kicks and turns them by the same water. A turn begins at whatever distance
lets that one person's feet land, and 60 of 60 different swimmers land it.

| | Measured, men and women | Ours |
|---|---|---|
| Time from the signal to leaving the block | 0.71 s | 0.745 and 0.76 |
| Speed off the block | 4.67 and 4.56 m/s | 4.18 and 3.87: **too slow** |
| Where the head goes in | 3.12 and 2.75 m | 2.95 and 2.83 |
| Deepest | 0.88 and 0.94 m | 1.20 and 0.89: the man goes **too deep** |
| Feet on the wall in a turn | 0.37 and 0.30 s | 0.32 and 0.33 |
| Hardest push on it | 1061 and 1044 N; 973 in another study | 1025 to 1518 |
| Speed off the wall | 2.19 and 1.83 m/s | 2.33 and 2.21: **too fast** |

## In the sea

`lib/open_water.cap` puts a swimmer in the sea of [keel-beach](../../keel-beach): every step it asks how high the sea stands and how it moves at each piece of the body, so waves lift them, turn them and
hold them back, and the water carries them. They are not told that there are waves. `lib/crawl`'s `looking(4)` brings the eyes up at every fourth stroke to see the way, and a swimmer who gets
a mouthful turns the face a little further to the sky at the next breath. In warm months at Whitehaven Beach they wear `STINGER`, a suit to the wrists and ankles, as
[Queensland's parks service advises](https://parks.qld.gov.au/parks/whitsunday-islands/visiting-safely) against marine stingers.

| | Measured | Ours |
|---|---|---|
| Speed kept in waves of 200 mm | 99.0 per cent, 33 swimmers; 95.1, 12 swimmers | 99.4 |
| Speed kept in waves of 400 mm | 91.8 and 95.8 per cent | 98.3: **too little is lost** |
| Speed kept with the head up all the way | about 89 per cent | 96.6: **too little is lost** |

The measurements are from sprints of 25 m in a wave pool. The speeds of ours are through the water, the mean of four ways across the waves. `programs/sea_checks` holds these, run from
`research/keel-beach/places`; `programs/sea_trial WHO HIGH SECONDS LOOKS` prints one swimmer's.

Assumed or left out: the hollow the head ploughs beside itself, in which the mouth opens, is 50 mm deep at 1.8 m/s; swimmers keep to their heading and do not roll with the sea; waves do not break
over them; how far the face turns up after a mouthful is ours.

## What there is to hear

`programs/heard` lists every batch of bubbles as the water shuts it in and every batch of drops as it lands, with where it is from the ear, for keel-physics' `plash_sound` to turn into sound;
`web/sound.py` makes that the page's files. Nothing is recorded. How the drops sound is partly a guess, and **no real swimmer has been compared**. Under water it still sounds as it does from the poolside.

## The water's side of it

`lib/wake.cap` tells [keel-physics' splash](../../keel-physics/lib/splash.cap) how each piece of the body bears on the water and goes through its surface. The wake, the trough beside
the body, foam, bubbles and drops come from that, and `programs/splash_checks.cap` there holds them to Kelvin's wake and to the bubble sizes measured in breaking waves. Added-up waves cannot pile against anything, so the water in front of the head is worked out apart, by `parts`: what stops there
climbs by v²/2g, and what hurries by dips. At a sprint that makes a collar about 110 mm high before the crown. Drops rise only by
how fast something crosses the surface upward and are slowed by the air as rain is; a hand leaving the water still throws a few of them about a metre, which nobody has measured on a swimmer.

## Bodies

Swimmers grow, with their hours in the water, into the build that `lib/bysport` fitted to tapes put round real ones: a wide back, full shoulders and upper arms, strong hips. Three of our men
(1, 17 and 45) and three of our women (22, 36 and 50) beside those measured (sources in `../README.md`), mm:

| | waist | hips | bent upper arm | thigh | calf |
|---|---|---|---|---|---|
| men measured | 784 | 957 | 348 | 545 | 376 |
| ours | 737 to 750 | 944 to 970 | 341 to 355 | 528 to 535 | 360 to 373 |
| women measured | 725 | 963 | 307 | 526 | 343 |
| ours | 686 to 710 | 917 to 962 | 312 to 315 | 504 to 524 | 329 to 340 |

The waists are still 3 to 4 cm too small. The men's chests are 1022 to 1024 here, where another thirty-three trained men measured 995, give or take 52; `../programs/bysport_checks` holds a swimmer made their size
to theirs at two heights. We found no measured chests for women who swim.

## What is not here


- The waves do not push back on the swimmer yet: the bow wave holds them back by a rule, beside the waves that are drawn. Waves do not break, and do not bounce off walls or ropes.
- On the page, going from a dive or a turn into the stroke is a blend of the two movements, not a swim worked out in one piece. The hedge and the sky are drawn, not a real pool.
- The trunk rolls because the stroke says so, not because the water turns it. Both arms do the same thing half a stroke apart; real swimmers favour a side.
- Set by eye, from watching films of swimmers: how close together the feet pass and how far the toes turn in, and how low the head and chest lie. We found no study that gives them.
- Set by eye: how far the hips roll, when the head turns, how deep a breath is, the beginner's wasted hand, bare toes, how long foam lasts and the ripples.
- How the kick is shared between hip and knee is taken from a study of a different kick, with both legs together under water, because we found no figures for this one.
- Only front crawl: no other strokes, and no dolphin kicks under water after a dive or a turn.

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
| What the kick adds | [Homoto 2024](https://doi.org/10.1080/14763141.2024.2424386) and [Silveira 2017](https://doi.org/10.1123/ijspp.2016-0232) (neither read in full), found through PubMed |
| Kicking alone: speed, and what it is worth when pulled along at 1.27 and 2.0 m/s, eighteen men | [Gatta 2012](https://doi.org/10.1080/14763141.2012.670663) (not read in full), found through PubMed |
| Kicking with a board, sixteen men, and how many kicks a second | [PMC6811994](https://pmc.ncbi.nlm.nih.gov/articles/PMC6811994) |
| Arms alone with a buoy, twenty-five men | [Schreven 2022](https://doi.org/10.3389/fspor.2022.758095) |
| How far they roll to breathe, and that it costs nothing, six men | [Payton 1999](https://doi.org/10.1080/026404199365551) (not read in full), found through PubMed |
| Catch-up and one-arm drills are slower, thirteen swimmers | [Arellano, as summed up here](https://coachsci.sdsu.edu/swim/biomechs/arellano.htm) |
| A long thin body's tail, and the water it throws back | Lighthill 1971, *Proceedings of the Royal Society B* 179 |
| How the pull lengthens from a long swim to a sprint | [Chollet 2000](https://doi.org/10.1055/s-2000-8855) (not read in full), found through PubMed |
| The bow wave: 12.1 per cent of all that held eight swimmers back at 1.89 m/s | [Wave drag in front crawl swimming](https://ojs.ub.uni-konstanz.de/cpa/article/view/684) |
| Speed in waves, and with the head up: 33 and 12 swimmers, 25 m sprints | [Kjendlie, Webber and Stanley 2018](https://doi.org/10.2174/1875399X01811010041) |
| How floating turns the body | [Yanai 2001](https://doi.org/10.1016/s0021-9290%2800%2900186-x) and [Psycharakis and Yanai 2018](https://doi.org/10.1080/02640414.2018.1436188) (neither read in full), found through PubMed |
| How much of a stroke is pull and push, and how long each stroke is, from seven tenths of top speed to all of it: twenty men in a flume | [Schnitzler, Seifert and Button 2021](https://doi.org/10.3389/fspor.2021.618990) |
| Hip and knee in a kick, both legs together | [Yamakawa and others 2022](https://doi.org/10.3389/fspor.2022.829618) |
| Weight of each part of a body | Winter, *Biomechanics and Motor Control of Human Movement* |
| Colour of deep water | Pope and Fry 1997, *Applied Optics* 36 |
| Tumble turns: time on the wall, push, speeds, where the turn begins | [PMC9354539](https://pmc.ncbi.nlm.nih.gov/articles/PMC9354539), [Puel 2023](https://doi.org/10.52082/jssm.2023.571) and [PMC6409673](https://pmc.ncbi.nlm.nih.gov/articles/PMC6409673) |
| Racing starts: block, flight, entry, depth | [elite starts](https://ojs.ub.uni-konstanz.de/cpa/article/view/6050/5530), [Honda](https://coachsci.sdsu.edu/swim/biomechs/honda.htm), [van Dijk 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7598512), [Thng 2020](https://peerj.com/articles/9208) |
| How a swimmer turns over in the air | [Taladriz 2016](https://doi.org/10.1016/j.jbiomech.2016.04.012) (not read in full) |
| Drag gliding under water | [Tor](https://coachsci.sdsu.edu/swim/hydros/tor.htm) |
| Bodies of trained swimmers | [33 men](https://wnus.usz.edu.pl/public_files/6/articles/1/190/1/367.pdf), [PeerJ 14635](https://doi.org/10.7717/peerj.14635), [Cortesi 2020](https://doi.org/10.3390/ijerph17062002), found through PubMed |
| Wave drag from towing: 13.7 per cent at 1.7 m/s, 11.5 at 2.1 | [Banks 2014](https://eprints.soton.ac.uk/371941) |
| Sizes of bubbles in breaking waves | [Deane and Stokes 2002](https://doi.org/10.1038/nature00967) |
| Lane ropes: 150 mm polyethylene discs on a 4 mm cable | [Malmsten](https://www.klubben.no/media/multicase/documents/1010002_information_gold_racing_line.pdf) and [Anti Wave](https://www.srsmith.com/media/177298/anti-wave-lane-line-data-sheet-1218.pdf) |
| Caps and suits: silicone, and knits for swimwear | [Wacker](https://www.wacker.com/h/en-us/medias/6858-EN.pdf) and [PMC12692783](https://pmc.ncbi.nlm.nih.gov/articles/PMC12692783), in `research/keel-materials` |
