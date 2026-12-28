# Keel athletes

**Status:** research prototype, stacked on #1248 (furniture), whose light tracer it uses. Not a supported contract. Not medical.

People of different builds, ages and colouring, running, jumping, sitting, kicking, handballing and bouncing a football, shooting and dribbling a basketball, and bowling a cricket ball. All Capstan: the bodies, the clothes, the hair, the grass and the camera. There is no C host, shader, graphics card, imported mesh, scan or photograph.

![Ten athletes](images/ten.jpg)

*Everybody here is invented, and so are their clubs.*

What each person can do, and how training changes it, is in [`training/`](training/README.md).

## Use it

```java
Paints p=paints();
Athlete a=person_for(adult_of(Grown.Woman,1690,57,26).trained(720),12,p);  // 1690 mm, 57 kg, aged 26, fit; the rest of them from the number 12
a.pose=running();
a.top=kit_(p,1,0xE9573F,0xF4F0E8,0x20242C,0,1);a.bottoms=kit_(p,6,0x20242C,0xE9573F,0xF4F0E8,0,0);
Camera_ c=view_(p,mm3(0,870,60),-48,9000,900,185,6);                     // where it looks, from where, and with what lens
a.enter(c);grassed(c);Pixmap picture=c.take(880,1100,48);
```

`programs/play WHICH SAMPLES WIDE` takes the ten pictures above (0 to 9), and with 10 added, the same moment close to the face.

| To choose | Write |
|---|---|
| A body | `adult_of(Grown.Man,tall_mm,kg,age).trained(0 to 1000)` |
| A moment | `running` `jogging` `marking` `sitting` `kicking` `handballing` `bouncing` `shooting` `dribbling` `bowling`, or a `Stance` of your own |
| Hair | `CROP` `SHORT` `PONYTAIL` `BUN` `CURLS` `BOB` `SHAVED`; `beard`, `shadow`, `grey` |
| Clothes | `sleeve`, `hem`, `neck`, `leg`, `loose`, `ease` in millimetres; `kit_` for the pattern, colours and number |

A `Stance` is written as one would describe it: how pelvis, chest and head are turned, and which way each limb points. Lengths do not come into it, so one stance fits every body.

## Everybody different

![Eight people from their numbers](images/eight.jpg)

```java
Athlete a=anyone(12,p);                                  // a whole person from a number: build, age, face, skin, hair, eyes
Athlete c=anyone_from(12,POLYNESIA,p);                   // the same from a place asked for; anyone_of_both(12,SOUTH_ASIA,EUROPE_NORTH,p) from two
Athlete e=person_with_skin(skinned(b,640),12,p);         // a body and a skin of your own; a face, hair and eyes that are often met with them
a.bare=true;                                             // a man in shorts, a woman in a sports bra and shorts
Athlete d=david(p);                                      // the one real person here, who asked for it: a likeness by eye, from shape numbers alone
Physique b=body_of(Grown.Man,1800,80,28,600,250,0,shares);   // or a body with the share of each muscle given
```

- **Face, skin, hair and eyes are picked together**, from one place or from two. Picking skin by itself and leaving the features to chance made people who looked like
  nobody, which is hurtful as well as wrong. Use the calls above; do not set `melanin`, `hair` and `eyes` by dice of your own. The differences between places are published
  measurements where we found any and by eye where we did not (`research/keel-visage/lib/folk` says which), and people from one place differ among themselves far more
  than places do. Nothing here can tell where a real person is from, and it must not be used to try.
- **Hands** (`lib/palms`): nails, knuckles, creases in the palm and wrinkles over the joints, the last two thrown from the person's own number. ![Four hands](images/hands.jpg)
- **Skin** (`lib/hide`): colour, undertone, mottling, freckles, moles and sun of one's own, with pores, fine creases and uneven oil close to. `lib/skin_tone` gives the colour for so much melanin and so much blood, worked out from how each takes up light; more blood shows in the face, less in the arms. The veins of an arm run on from the pattern Keel's hand library gives the same number. Each runs one way, up the arm, and ends in a wider one; how the elbow is joined, and how often, follow counts on 1,602 people. No vein shows from end to end: each comes up to the skin for a few centimetres, kinks, forks and sinks, as photographs of ten athletes' and gym-goers' arms on Pexels and Wikimedia Commons show. The photographs were only looked at; none is kept here and nobody's own pattern is copied. The lean have more, side by side up the forearm.
- **Wrist** (`lib/palms`): arm, wrist and hand are cut from one clay by one rule, so they neither gap nor overlap. The wrist has a mesh of its own, half a millimetre fine, with its creases and tendons. The finer mesh is only there.
- **Hair** comes from Keel's hair, `research/keel-hair` (#1378): `anyone` gets a cut, a curl and a colour of their own from `hair_of`, and an old `cut` and `hair` still work (`lib/barber`). The files are copies of that branch at `e9976450`, unchanged and in the same places, so that the two meet cleanly.
- **Shoulders and chests.** A shoulder hangs at 818 thousandths of height (Drillis and Contini, 1966), where it used to stand at 854, as if everybody were shrugging. A man's chest reaches down to a rounded fold below the nipple, about 17 cm under the notch of the breastbone; it used to end 5 cm higher. The proportions of a lean chest and middle follow one consenting adult's, judged by eye.
- **Middles** (`lib/belly`): abs in two to four rows, never quite level; the teeth of the serratus; flat bellies; round ones; and navels of three kinds.
- **Muscle** (`share_of`): each of eleven muscles has its own share, so nobody's shoulders, chest, back, arms, glutes and legs are all in proportion. `shares` lets training change them.

`programs/people NUMBER VIEW SAMPLES WIDE` photographs one.

## Muscle and fat

![Six builds in plain clay](images/builds.jpg)

```java
Physique b=weighed(adult_of(Grown.Woman,1640,88,44).trained(250));   // where her fat lies follows from sex, weight and her own number
Physique d=weighed(dancer_of(1650,49,27));                           // a ballerina: slight above, long and strong in the leg
Physique e=weighed(male_dancer_of(1760,68,25));                      // a man who dances: fuller than she is, and still long
Physique h=built_for(IN_SWIMMING,Grown.Man,7);                       // the seventh of a list of swimmers (`lib/bysport`, `$BYSPORT`)
Physique f=weighed(footballer_of(Grown.Woman,1690,66,25,7));         // a footballer, build number 7: fuller hips, seat, thighs and calves, under a layer of fat
Athlete a=somebody_with(player_of(Grown.Woman,7),7,p);               // number 7 of a whole list, height, weight, face and skin and all
Swaying w=swaying();   w.live(b,r,17);                               // before each body_clay of a film: what is soft lags and settles
Girths g=girths(b);Girths e=expected(b);                             // what a tape finds, and what it finds on the average person
```

**Racing suits and stinger suits** (`lib/suit.cap`): set `bare`, `suit` (mm down the thigh, or `STINGER` for neck to wrists and ankles) and `under`, the kit of `SUIT_CLOTH`. A woman's racing suit has an open back, its straps joined between the shoulder blades over a keyhole, and covers all that a bra does in front and at the sides; a man's goes from the waist. Edges are bonded, seams taped, and with `style:1` the panel down each side has the kit's second colour and the seam thread the third. A stinger suit has a collar, a zip in front, seams round the arms, and gathers where a joint bends. Wet, by `sweat`, the knit is darker with a film of water that shines; it is always opaque. `research/keel-wardrobe/programs/bathers.cap` photographs them close to.

**A woman always wears a bra.** It is a rule of the body and not of the clothes: every woman is made in the shape a bra holds her in, and `enter` puts one on her under a shirt, a singlet or nothing. A swimsuit has its own. `a.b.bra` chooses which before she is weighed or drawn: `SPORTS_BRA` (nobody need say), `EVERYDAY_BRA`, `LEOTARD_BRA` or `RACING_BRA`; any other number is a sports bra, and there is none for going without. Each lifts, gathers and flattens by its own amount and lets her move by a third to a half of what she would. Of 124 women scanned without and with two moulded bras ([PMC10002063](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10002063/)), the fullest point came up 12 and 22 mm and the two came 17 and 21 mm nearer to each other; the everyday bra here does the middle of that, and the rest is set by eye. Clothes go straight across from the fullest part of one side to the other (`clothed_clay`), within 4 mm, where the skin between goes in 21 to 33. Checked by `bra_checks` on three women standing, on the back, bent forward and upside down.

**Fat** (`lib/fat`). Men lay it down first at the belly, women at hips, thighs, breasts and the backs of the arms, and each person leans one way or the other by their own number. A heavy belly hangs over the groin, a heavy man has a chest, and skin folds where a trunk bends. Soft parts hang towards the ground whichever way a body is turned, and with `Swaying` they bounce on a spring: about three swings a second, settled within three.

**Dancers.** Muscle on a leg used to stop short, so a thigh was thinnest above the knee instead of at it, on everybody. The two heads beside the straight muscle, and the hamstrings, now run to the knee, and every thigh tapers all the way. `long_` in a `Physique` says how evenly a leg's muscle is carried along it: 0 usual, 1000 a ballerina, 500 a man who dances. Their builds are held to measured dancers; how much `long_` changes a shape is by eye.

**By sport** (`lib/bysport`). `built_for(sport,sex,n)` makes the nth player of twelve sports, with the height, weight and girths of players who were measured. How big each group of muscles is was then found by fitting, so these are sizes that explain the tape and not measured muscles. `taped_players` says who was measured: men in all but water polo, women in soccer, swimming, distance running, lifting, rowing and water polo. **Women in the other sports are our estimate**, because we found no such measurements. The broad backs of swimmers, rowers, lifters, gymnasts and water polo players, and the full shoulders of most of them, are ours: larger by what is known of the sport and not by a figure. Such a back grows out to the side, and much less in thickness; one that is only naturally broad is as it was. A swimmer made the size of thirty-three men who swim (1829 mm, 75 kg) is held to their chests at two heights: 102 cm where they had 99.5, and about 91 over the foot of the breastbone where they had 90, and as deep from front to back. A tape low on the chest is 10 cm shorter than one under the arms, so ask where it lay before comparing. Rowers still come out too big round, at 102 cm for a man and 93 for a woman, against 92 to 98 and 76 to 81 at the [2022 World Championships](https://doi.org/10.3389/fspor.2023.1115336). How that tape was held is not said; those men of 91 kg have a smaller chest than our gymnasts' source gives men of 66 kg, so some of the gap may be the tape and not the body.

**Three layers** (`lib/layers`, `lib/muscles`). The skin is the body everybody wears. Beneath it the muscles can be had by themselves, and the fat is what lies between the two:

```java
Cast m=muscles_of(b,r,112,lo,hi);  Laid_ w=muscles_laid(m,b,r);  parted(m,w,b);   // the muscles, which one lies where, and the borders between them
int t=fat_at(b,r,tag,p);                                                          // how thick the fat should be at a place, tenths of a mm
int v=fat_inside(b);                                                              // fat inside the belly, square cm of a slice across it
```

How thick the fat is differs from place to place, between women and men, and from lean to heavy. Eight places come from ultrasound of 42 judo athletes, and three or four from some 1,900 Italian adults of ordinary weight and above. Between those, the figures are our estimate. Each muscle is then made larger or smaller until that much fat fits between it and the skin. Nothing about the skin changes, so clothes, tapes and carried people are as they were, but for the waist.

Fat inside the belly lies behind the muscle and pushes it out. Its amount follows scans of 1,787 adults by sex and age; how it grows with weight is ours. It makes a waist grow with age, which it did not do before.

`programs/peeled WHO POSE HIGH` draws the muscles from three sides, the fat laid over half of them, the skin, and the belly cut across. Forty-seven muscles, tendons and bones are named there, each with its fibres; deep muscles are left out. `muscle_at` says which is uppermost at a place on a limb. `programs/layered WHO VIEW SAMPLES WIDE` photographs the same layers, and the same person in their own skin; `peeled` is quicker and shades everything in one plain light.

**Muscle, moving.** A muscle that shortens gets thicker and one that is stretched gets thinner (`lib/swell`), so that it holds as much as before. Where there is a long tendon the belly takes all of the change, and a muscle whose pull is known stands out more. `strained(r,side,leg,arm)`, or `a.strains(side,leg,arm)` for an `Athlete`, takes how hard each muscle of `lib/brawn` pulls; `r.pulls` takes the fifteen groups of `lib/pulls`. How much, at the hardest pull with the joints held still: the calf's two heads 10.5 percent and the soleus 20.5, half of how much thicker scans found them ([Maganaris and others 1998](https://doi.org/10.1111/j.1469-7793.1998.603be.x): the outer head 36 to 47 percent, the inner none, the soleus 38 to 47); the front of the thigh 9, half of what 15 soccer players' did ([SpringerPlus 2013](https://doi.org/10.1186/2193-1801-2-548)). Half, because a muscle that thickens pushes in as well as out; that half is ours. The broad muscle of the back has 22, which moves the skin beside the blade about 8 mm; the rest have 7. Those are by eye: no figure was found. Two thirds of it is there at a quarter of the hardest pull, as in those players. What is there, and what each does:

| Muscle | At rest | Moving |
|---|---|---|
| Chest | Down from the collarbone, across from the breastbone, a lower edge that rises to the arm | Drawn up and thinned by a raised arm, bunched by arms crossed in front |
| Trapezius | From skull, between the blades and low spine to the point of the shoulder | Rises with the arm and with the work of the neck |
| Broad muscle of the back | From flank and low back to the arm; slimmer on women than it was | Drawn out by a raised arm; stands out down the whole flank when it pulls, as at the end of a rower's stroke |
| Over the shoulder blade | Two bars and the blade, which shows under the skin of anybody lean: its flat stands up, a hollow runs down its inner edge and under its tip (`lib/blade`) | The blade slides after the arm and turns as it goes up, 50 degrees by the time the arm is upright, as bone pins in eight people found ([McClure and others 2001](https://doi.org/10.1067/mse.2001.112954), found with PubMed, not read in full), so its tip swings out to the flank. Where it lies and how far it stands up are judged by eye from film of one consenting adult. On people carried by their bones it turns too: every corner over it goes in or out by what the blade does there in that pose, and a shirt close to the skin rides over it |
| Long muscles of the back | Two ridges and a furrow from the pelvis to the neck | Stand up as the back arches; the furrow goes and the spine's knuckles show as it bows |
| Straight muscle of the belly | Two to four uneven rows of round bellies between tendons that wander, an outer edge | Bunches bowed, flattens arched |
| Slanting muscle, serratus | Full above the hip bone; four staggered fingers down the ribs | Follow the trunk only |
| Shoulder, three parts | Front, side, back | Each fattens as the arm goes its way |
| Biceps, triceps, forearm | Two heads, two heads and five bars | Biceps bunches as the elbow bends and the triceps is stretched flat; the forearm fills as the hand shuts, and on the side the wrist bends to |
| Buttocks | Two, with a cleft, following the thigh | Bunch with the leg behind, as in an arabesque; flatten and spread in a squat or a chair |
| Front of the thigh | Straight muscle, outer and inner heads, inner thigh | The straight muscle, which crosses the hip, changes with hip and knee; the heads beside it thin as the knee bends |
| Back of the thigh | Two, from the seat bone to either side of the shin | Fatten as the knee bends, thin as the hip does |
| Calf, shin, outer shin | Two heads, one beneath, two in front | The two heads and the one beneath bunch, and their lower edge climbs a little, as the heel comes up; the shin's own fills as the toes do |

`programs/sheet WHO POSE HIGH` draws any of sixteen builds in nineteen poses in plain clay from four sides; `programs/jog WHO FRAME HIGH` is one frame of somebody jogging, with the sway.

## Breathing

```java
Lungs l=lungs_of(b);           // how much this person's hold: full, at rest and emptied. An Athlete and a MovingPerson have theirs already: a.lungs
l.quietly(17);                 // somebody at rest, about fifteen breaths a minute; or
l.moves(-900,17);              // out at 900 ml a second for 17 ms: never more than is there
r.breathes(l.shows());         // the ribs, the belly and the shoulders follow, on the clay and on people carried by their bones
int pa=l.blows(3200,240);      // an instrument: wants 3200 Pa in the mouth while 240 cubic mm pass the reed; gives what can really be made
l.gulps(1800,1);               // a quick breath in through the mouth
```

`at_pose`, `at_rig` and `settled_at` read `a.lungs` by themselves. The breastbone goes forward and up, the low ribs out to the side and the belly forward; women use the ribs more and the belly less. A deep breath also straightens the upper back and lifts the shoulders and head, and a hard breath out rounds it, 15.9 degrees and 13 mm between the two, as X-rays of 40 adults show ([Burgos and others 2021](https://doi.org/10.3389/fmed.2021.699357)); in quiet breathing the back keeps still. A shirt follows the breath. Sizes follow height, sex and age. `lib/lungs` needs no body: `$AIR` in `sources.sh` is all of it. How hard somebody can blow falls as their lungs empty, and `effort` says what muscle must add to the spring of the chest: full lungs have to be held back, and nearly empty ones pushed. When an athlete breathes, and how that powers a move, is for `training/`; here there is only a quiet breath.

## Made once, then carried

Making somebody takes about two minutes on one core. `moving_person(a,paints)` does it once, in a rest pose, and gives a `MovingPerson`: every corner of their skin, clothes, hair and shoes with four bones at most and its share of each.

- `at_pose(stance)` and `at_rig(rig)` carry them by those bones alone, which is what a game needs. Skin is within 0.6 mm of the clay on the average standing, 1.1 mm running, 1.7 mm in a kick or sitting and 2.5 bowling: 19 corners in 20 are within 7 mm in a kick and 11 bowling. The fold where thigh meets trunk is learnt from the clay when somebody is made, as the swelling is.
- `settled_at(stance)` also puts trunk, arms and legs back on the clay, for a film: 0.2 mm on the average.
- `moves_between(rest,rig)` is the 64 moves by themselves, twelve numbers each, for a program that carries the skin its own way.

**Bulge.** `at_pose` and `at_rig` also swell each muscle as `lib/swell` says. When somebody is made, each muscle's clay is thickened in turn, and each corner of skin and close cloth keeps how far that moved it. Carrying adds those up. On one core, 64,000 corners take 12 to 13 thousandths of a second to carry with the bulge and the hip's fold (a whole person of 1.1 million, 220). A man on his toes had calves 2.1 mm from the clay on the average, and now 0.6 mm. Fill `rig.pulls` first and muscles that work hard stand out.

**Sway.** `w.lively(w.rigged_in(stance),ms)` in place of `at_pose(stance)`, `ms` being the time since the last one, and what is soft lags, bounces and settles.

Loose cloth does not swing when carried. `programs/borne_fit` found how far the skin about each joint shares its bones; `programs/borne_checks` holds it to what is said here.

## Clothes

Cloth is a material, and every garment keeps to the same rules without being asked (`lib/cloth_rules`). Those for cloth that moves (`lib/cloth_limbs`, `lib/cloth_skirts`, `lib/cloth_moving`) are in every program too, but for one that leaves them out with `$(without "cloth_moving")`, as those do that write people out with their bones:

1. It stays outside the skin, and garments stay in the order they were put on. Which lies over which is found from the clothes themselves (`cloth_order_`): when it was taken from the order in the list, a bra listed after a T-shirt was drawn over it.
2. A hand or a forearm presses cloth in and takes the cloth about it along, so it makes a dent and not a hole. Evening the dent out lets some of the cloth back, so it is pressed 8 mm further than the hand goes, and once more after that. A sleeve is kept off its own upper arm too, which swells as the elbow bends.
3. A raised thigh pushes cloth aside: a shirt lies over it, and the leg of a pair of shorts hangs from it, close on top and loose below.
4. Skin and shorts that something covers lie 8 mm further in, and close to the hips, so there is nothing to come through with. This fades out before any edge one can look in at.
5. Where a fold of shorts still dips into the shirt over them, it gives way inward as far as the body lets it, and what might still show through is not drawn: a bit of shorts goes undrawn only while the shirt covers it. This is then looked at corner by corner, against the shirt as it is drawn and for all of what is under it, up to 25 mm through: a raised thigh carries cloth in under a hem that hung far below it, a hand presses the shirt into the waistband, and a bra's straps lie close under a shoulder. No thread is drawn out to more than twice its length and 1 mm. A shirt's hem goes with the bones, as it did before there were rules: hanging it from the hips in one piece, and lifting it off the shorts, had fewer places showing through and tore a heavier woman's singlet.
6. A sleeve goes with its arm, and the side of a shirt or of shorts with the trunk, however broad the hips: the two are told apart by which way the cloth faces (`beside_an_arm`, in `lib/rig`), evened out along some 25 mm of it. By distance alone, a broad woman's clothes went off with her arms and left her side bare. Above the waist a shirt shares the pull of an arm with the cloth beside it (`shares_evened_above`), or its sleeves tear at the armpit when both arms go up.
7. Knit worn close folds where a joint bends, at the hip, seat, knee, elbow, armpit, ankle and waist, and is smooth again when it straightens (`lib/creases`). `moving_person` gives these to whatever lies on the skin with nothing loose over it. Where they lie, how high they stand and how soon they come is set by eye.
8. Close cloth shares the pull with the cloth beside it, so it stretches across a hip and does not tear there. What lies on other close cloth, a leotard on tights, is held to it, as far off it as it was put on. Tights under a leotard, and skin under both, are not drawn further than about 12 mm in from the edge, and in that last strip the edge presses in what is under it, as elastic does.
9. Where a hem is drawn tight over something loose, as the ribbing of a jumper is over the legs of shorts, the loose cloth gives way all about it, down to 2 mm off the skin (`presses`, in `lib/tailor`, while a garment is fitted). Before, such a hem lay inside the shorts at one place and outside at the next, and looked torn. Seen clean in pictures of five people; no check asks for it.
10. The top of a shoulder is its own arm's nearly as far as the neck, for whatever is worn over it: a raised arm swells up under the cloth there and lifts it. Before, the arm pressed that cloth into the shoulder, and skin came through beside the neckline of a leotard: 184 of 22,159 points up to 7 mm inside with both arms overhead, and now none.

11. Skin that a garment covers is not drawn where it has come up to 25 mm through it, as at the front of the armpit with hands on hips. Only skin that lay under it at rest is asked, so a hand or an arm on a shirt is always seen.
12. A shirt lies over shorts only where there are shorts under it, and slides on them as it does on skin. Before, cloth just above a waistband was pushed out 4 mm with it, and a ragged line ran across the shirt there.
13. A garment moves as one sheet. Bones carry each corner by itself, and where many meet, as at an armpit, that left the cloth bumpy and chequered. So the carried cloth is smoothed, and then given back the folds it was made with, turned the way the cloth now lies. Creases as narrow as the 10 mm squares it was worked out in are left out, except at an edge, and what is drawn between those squares bulges as the sheet does. A hem's turned edge stays as far from the hem as it was made.
14. On top of a shoulder a sleeve is not kept off the trunk, which ends inside the arm there. Keeping off it drew a ridge round the sleeve.
15. A skirt hangs and swings by itself (`lib/cloth_skirts`): any garment that goes round both legs at once is found to be one, a sports dress as well. A light net, 48 threads down and a ring for every 30 mm, is held at the hips. It has weight, the legs push it from within, its folds let it open to a quarter wider, and no thread hangs further down than it is long. Its slant hardly gives, so in a turn it winds round by 15 to 20 degrees and no more. Under it nothing is left out or pressed in, since it lifts. A page that draws people live takes the light net (`cloth_skirt`, last word `true`), which costs a bit under half as much and is worked out without the rest of the rules. The skirt as drawn goes with its net, folds and all.
16. Loose clothes lag when the body starts and carry on when it stops, the more the further off the body they hang, up to three quarters of the room there is.

A program that carries close clothes itself gets rules 7 and 8 from `lib/layered`, which is in none of the shared lists, since only dancers and the like wear one close thing over another: name it after `lib/borne`. First `shares_evened(l[i],CREASE_PULL)` for each piece worn close, then `find_what_gives(b,rest,l)` for all of them, then `on=held_close(b,rest,l,close,seed)`, where `close` says which of `l` they are, innermost first; and in each pose, once all has been carried, `ride_on(on,o)`.

- **In a still**, `enter` hangs the clothes by these rules. **Moving**, `moving_person` measures once what there is to keep and `at_rig` keeps to it in every pose. `w.clothes.off=true` leaves it out, to see the difference.
- **A garment that swings by itself**, such as a tutu, keeps its own points off the body with `cloth_leg`, `cloth_arm` and `cloth_hand`: `l.keep(x,y,z,more)` says where a point has to go. A push is not speed: a cloth that takes it for speed is flung. An arm always counts as over a skirt, however low it hangs when the skirt first settles; pass 1 for `was` to `cloth_side` where it begins under what is worn, as under a cloak.
- **For rules 15 and 16 time has to pass:** call `lively(rig,ms)` for each picture of a film. `at_rig` and `at_pose` hang everything still, and begin anew.
- **Only cloth from `lib/tailor` is dented smoothly**, as its corners are drawn between those of a coarser cloth. Other garments are kept out corner by corner.

What it cost before rules 5 to 8 came in, on one core through the C back end, for a whole person whose shirt and shorts have 650,000 corners: 59 thousandths of a second to pose them without the rules, 114 with them, and 205 when a hand presses on cloth. It grows with the number of corners, so people made lighter for a crowd or a game pay less; that has not been timed. What there is to keep takes 2 to 3 seconds to find, once.

## Meeting other things

`touch_of(clay,place,reach)` in `lib/touch` says how far any place is from somebody's skin, which way is out, and which part is nearest. `rounds_of` gives 70 rounded pieces that cover the same body, always in the same order, for a physics engine; `rounds_at` carries them to another pose. Neither moves anybody: that is for whoever keeps bodies and things apart.

## How it works

| File | What it has |
|---|---|
| `lib/build`, `lib/rig`, `lib/plays` | What a body is like, where its bones lie in a pose, and the poses |
| `lib/clay` | One continuous surface melted together from bars, with groups that melt only at the joint they share, so a hand on a hip does not weld |
| `lib/flesh` | About 200 muscles, bones and pads of fat, joints crossed where they cross them, thicker as they shorten |
| `lib/fat` | Where fat lies, how it hangs and how it sways, and the girths measured people have |
| `lib/swell` | How full each muscle is in a pose |
| `lib/brawn` | What each muscle of the leg can do: force, length, speed and lever |
| `lib/lungs`, `lib/breath` | How much air a person holds, how hard they can blow, and how the trunk moves with it |
| `lib/head` | Whose face it is, and where it sits on the neck. The face itself is Keel's shared head, [`research/keel-visage`](../keel-visage/README.md), which has no neck of its own |
| `lib/own_face` | The front of anybody's head as a fine mesh: the mean face of `lib/face_table`, moved by what is theirs, where they are from, what they weigh and what they feel, made smooth and coloured |
| `lib/face_table` | That mean face: the 468 marks of MediaPipe's canonical face (Google, Apache License 2.0), at measured sizes |
| `lib/sheet` | How such a face lies on the shared head, and how the skull and hair follow it, so that there is no seam |
| `lib/whiskers`, `lib/no_whiskers` | Beard and stubble that grow out of such a face; in the plain form stubble is painted on and nobody has a beard |
| `lib/cloth_near` | What is near what among clothes that move, and how close knit shares its pull; for `lib/creases` and `lib/cloth_moving` |
| `lib/balls`, `lib/no_balls` | What each kind of ball looks like; the plain form is for people who have none |
| `lib/palms` | The hand everybody wears, which is Keel's own, [`research/keel-hands`](../keel-hands/lib/worn.cap): its bones, pads, creases and nails, put on the wrist, and closed on whatever is held |
| `lib/thews`, `lib/neck` | The 26 muscles of a neck and which way each turns it; a head that only they can move, and somebody minding where it looks |
| `lib/outline`, `lib/easel` | The line of chin and throat, measured; and plain clay, for looking at a shape |
| `lib/tape` | A tailor's tape, for holding a body against published girths |
| `lib/felt`, `lib/tailor`, `lib/shod` | Clothes cut round the body in a fitting room, then carried on it into the pose by extended position-based dynamics; shoes and socks |
| `lib/tresses`, `lib/person_parts` | Hair by the strand, brows, lashes, beards; the colouring of skin and eyes |
| `lib/camera`, `lib/paints`, `lib/oval` | Paths of light from a sun and sky, light spreading under skin, hair lit along its length, a lawn of real blades, balls and a bench. The sky that lights people is no bluer than daylight of 12,000 to 15,000 kelvin by the CIE's formula (which kelvin is our choice); `c.backdrop=IN_A_ROOM` is a pale room with one window where `c.sun` is, with no grass under it |
| `lib/moves`, `lib/sports` | Movements through time, and the seventeen written so far |
| `lib/gait` | Running, sprinting, stopping, setting off, turning and jumping, worked out step by step for one body |
| `lib/pulls` | Which muscles are pulling at a moment of a movement, and how hard; after `$PHOTO`, as `$PULLS` |
| `lib/gear`, `lib/matches` | What games are played with, and twelve people playing |
| `lib/hide`, `lib/veins`, `lib/blade`, `lib/belly`, `lib/anyone` | What makes one person's skin and trunk theirs, and a whole person from a number |
| `lib/touch` | How far a place is from a body, and the body as rounded pieces |
| `lib/person`, `lib/scenes` | Everything put together |

## On their feet

`lib/afoot.cap` (`$AFOOT`, after `$FOOTWORK $BRAWN $WALKED`) is how anybody stands, sets off, walks, turns and stops, for every program. A program says where to go, which way to stand and what to look at, and cannot move anybody itself:

```
Afoot a = afoot(body, own_walk(body), 0, 0, 0, 7);     // `own_walk` once a person; 7: whose habits
a.goes_to(3000, 12000, 1200);                          // mm, and mm a second at the most
a.lives(16);                                           // ms go by
Stance p = a.stance();
```

They move only when something allows it. Only a foot on the ground pushes (`keel-physics/lib/footing.cap`). A foot leaves once their weight is over the other, lands where it will catch them and within a leg's reach, and stays where it landed. They turn by stepping round. Nobody stands still: they breathe, sway, shift their weight, look about and now and then move a foot. What would make them fall they do not do, or not yet. Pushed too hard they fall, and `falls()` says so.

`lib/gestures.cap` (`$GESTURES`, after `$MOVING $FOOTWORK`) is what they do with their hands and heads as they stand: talk, tell, shrug, look at a phone, fold their arms, wave, clap and eight more. `gesturing(body, stance, gesture(GESTURE_TALKS), ms, hand, who)` puts one on top of however they stand. `gesture_checks` holds that each comes back to where it began, stays within what a body can do, and has no jump in it. How far and how fast each goes was set by eye, not measured.

`afoot_checks`, eight people, 208 checks, all passing:

| What | Here | Measured in people |
|---|---|---|
| Standing: how far the push under them wanders | 8 to 12 mm a second | 9.2, give or take 1.6 (Błaszczyk and Beck 2023) |
| Right round on the spot | 2.8 to 3.4 s, by steps | sooner, about 2 to 3 s (Khobkhun and others 2021) |
| Jostled at 0.2 m/s from a side; pushed from behind at 0.6 | They stay up, stepping if they must | |
| Hit from a side at 1.8 m/s | They fall | |
| Sent somewhere new every few seconds for 40 s, at random | At most 1 in 20 falls. In longer runs, 3 of 480 | |
| Feet that slide, hang or sink, by `lib/possible` | None | |

**Limits.** Up to about 2 m/s: running is `lib/footwork` and `lib/errand`. Flat ground, no stairs. They do not see each other, so a program must steer them apart. Told to turn back at a fast walk, a trailing ankle bends up to 30 degrees past its limit for a tenth or two of a second, and `lib/limits` puts it right as it is drawn. While walking they take less of a push from a side than while standing: at 0.4 m/s most fall. How long they look at a thing, how far hips tip and how often a foot moves are by eye.

## Ball sports, moving

![Twelve people playing ball sports](images/sports.jpg)

```java
Movement m=sport(DROP_PUNT);Played g=played(a.b,m);      // a kick, worked out for one body
a.pose=g.at(a.b,ms);                                     // that body at a moment of it
Hit h=g.hit(a.b);                                        // where the ball is met or let go, and how fast the foot, hand or bat is going
```

Seventeen movements (`lib/sports`): running; a drop punt, handball and mark; a jump shot and a netball shot; fast bowling and a cover drive; a shot at goal and a header; a serve and a forehand; a spin pass, a volleyball spike, a hockey hit, a swing with a round bat and a golf drive. All are right-handed; `mirrored` turns a pose about.

```java
Movement r=run_at(b,7000);                               // this body running at 7 m/s: its own steps, for as long as you like
Goer g=goer(b,4000);g.step(4600,0);g.stops(120);            // or a path, a step at a time: lib/gait.cap says how to set off, turn, stop and jump
List<int> w=pulls_at(b,played(b,r),120);                 // how hard each muscle is pulling then, 0 to 1000
```

Running is held to what was measured on real runners: how long each foot is down, how far a step goes, and how far thigh and knee swing. [`training/MOVES.md`](training/MOVES.md) lists every move, what it was checked against, and which are still by eye.

- **Feet do not slide.** The foot that is down stays where it was put, and the body goes over it. A swinging knee bends as far as it must to clear the ground.
- **Bodies fall as they should.** In the air the hips follow the pull of the earth from take-off to landing.
- **Hands keep hold.** The path of a bat, stick, racquet or club is written, and the arms bend to reach it, whoever is holding it.

`programs/match WHICH LATER SAMPLES WIDE` takes the twelve pictures above, with `lib/plain_arms` in place of `lib/veins` to fit the compiler, so nobody in them has veins on their arms; `LATER` is 1000 for the moment the ball is met, more for after and less for before. `lib/gear` makes the bat, racquet, stick, round bat, club, pads and cap.

## Football

[`football/moves`](football/README.md) has the moves of Australian rules, women's game first. `football/match` has two invented sides of sixteen and an umpire, sized as a women's league squad was measured. Each player's body, and how fast she runs, how high she leaps and how hard she kicks, come from the training that goes with where she plays ([`training/`](training/README.md)); `match/theirs.cap` puts a football move to her own time, with the ball in step. Tackles and rucks are the exception: they are recordings, made for two bodies of a given size. `figure`, which writes one player at one moment to a file (`lib/carry`) for [`research/keel-sport`](../keel-sport/README.md) to stand on a ground. For players seen from the stands `a.few` and `a.coarse` draw fewer, thicker hairs and simpler clothes: a player who took two and a half minutes to make takes 30 to 50 seconds.

## The neck

![Three heads and necks, before above and after below](images/necks.jpg)

- **It curves.** Six joints run from below the seventh vertebra to the skull. Of a turn, six tenths is made above the second vertebra, as in people; the split of a bend is a round figure.
- **It stops.** A head asked to go further than 58 degrees down, 59 back, 42 to a side or 71 round goes that far and no further.
- **Its muscles hold on to bones.** Sternomastoid runs from behind the ear to breastbone and collarbone, splenius from the skull to between the blades, and trapezius from the neck to the point of the shoulder. The first two thicken as they shorten. The shoulders stay where they are when the head moves.
- **The head stands forward,** over the front of the shoulders and not behind them.

![Before above, after below: a man and a woman in clay](images/neck-lean.jpg)

*The neck leaning further forward, with the muscle from behind the ear slanting to the breastbone.*

### Chin and throat

![Before above, after below: a man, a heavier man and a woman](images/chins.jpg)

The jaw keeps its edge from the chin back to the ear. Behind the chin hangs the hyoid, seated against the neck, with the floor of the mouth running back to it as one broad mass; heavier and older people have more there. As a head bows, voice box and windpipe give way, so a chin comes down in front of the neck and not into it. `programs/chins 0` to `3` draws a man, a woman, a heavy man and an older woman in five positions from four sides, and `lib/outline` measures the line of a throat as an orthodontist would.

### Moved by its muscles

![A jogger looks over her shoulder; and the same neck in clay, its muscles reddening as they pull](images/looking.jpg)

```java
LivingNeck n=living_neck(a.b);Minder k=minder(n);        // a head with weight, on 26 muscles; and somebody minding where it looks
k.look(n,60,5,0,1000);k.live(n,400);                     // sixty degrees left, five down, at ease: and four tenths of a second later
Rig r=rigged_living(a.b,a.pose,n);                       // that moment, on a body
a.looks_to(60,5,0,400);                                  // or all of it at once, for a picture
```

- **There is no other way to move it.** `LivingNeck` is a closed type and `nerve` the only way in; `refused/` shows the compiler saying so.
- **Which way a muscle turns the head is not written down.** It follows from the two bones it joins: the left sternomastoid turns the head right, and pulling alone gives the lean and turn of a wry neck.
- **The eyes go first,** the head a tenth of a second or more later, and the eyes come back to the middle as it arrives.
- **Poses use them too.** Whoever holds a turned head in a `Stance` has the muscles for it standing out, as hard as that takes.

`programs/minding WHO FRAME` draws one frame of a film of it, and `programs/glance MS SAMPLES WIDE` photographs the jogger.

`programs/turns 0` (a man), `1` (a woman) or `2` (a heavy man) draws a plain clay head and neck in six positions from four sides, to be looked at after any change.

### What a muscle can do

`lib/brawn` gives each muscle of the leg and arm its strength, for whoever makes movement out of muscles. `leg_brawn(b)` takes a `Physique` and gives twelve: hip flexors, glutes, hamstrings, rectus femoris, vasti, gastrocnemius, soleus, the shin's front, the great adductor of the inner thigh, the short head of the biceps femoris, which bends the knee and does nothing at the hip, and the two straps, sartorius and gracilis, which fold the knee while the thigh comes forward. `arm_brawn(b,way)` gives thirteen of the arm, for lifting it forward, lifting it sideways, or bringing it across the chest: three parts of the deltoid, two of the chest, lats, teres major, supraspinatus, biceps, brachialis, brachioradialis and two of the triceps. Its shoulder angle is the arm against the shoulder blade, which turns too once an arm is past 30 degrees: `blade_less` takes that off an angle measured from the chest. `hip_side_brawn(b)` gives six that move a leg out to the side or bring it in, which is what keeps somebody level on one leg. `trunk_brawn(b,way)` gives six of one side of the waist, for bowing, leaning or turning, and `trunk_turns_at` what both sides do together. A spine shares a bend over five joints; here it is one. Each has its greatest force in newtons, the length of its fibres and tendon, its top speed, and its lever at hip, knee and ankle at any angle. How long it is comes from the levers, so the two never disagree. `strong_at`, `quick_at`, `taut_at` and `tendon_at` say how a pull changes with length, speed and stretch. `held` is what a muscle's own work puts on its tendon, and `borne` adds what it pulls because it is stretched, which matters low in a squat. It draws nothing and needs no flesh.

A person's own figures come from how much of them is not fat, how tall they are, how long their legs are, and the share each muscle has of them. Fat adds nothing.

| What | Where from |
|---|---|
| Size, slope, fibres and tendons | A model of the leg made from scans of 24 young adults and 21 dissections ([Rajagopal and others 2016](https://doi.org/10.1109/TBME.2016.2586891)), with fibres and tendons lengthened as [Lai and others 2017](https://doi.org/10.1007/s10439-017-1920-7) found bent knees need |
| Force for each square centimetre | 35 N, ours. That model uses 60, which its authors call high; 11 to 47 had been reported ([Arnold and others 2010](https://doi.org/10.1007/s10439-009-9852-5)). At 35 people are about as strong as people measured |
| Glutes 79 mm and hamstrings 61 mm behind the hip, standing | [Nemeth and Ohlsen 1985](https://doi.org/10.1016/0021-9290%2885%2990005-3) (not read in full) |
| Great adductor 15 mm behind the hip, standing, and most at 75 degrees. A straight muscle's lever goes as a sine, so those two make its most 58 mm. The glutes' falls as the hip bends | Nemeth and Ohlsen 1985 |
| Four fifths of the great adductor straightens the hip | [Takahashi and others 2025](https://doi.org/10.1152/japplphysiol.00600.2024) (not read in full) |
| Sartorius and gracilis: size, slope, fibres and tendon | Rajagopal and others 2016, their Table II. Their levers at the hip and knee, and the angles at which they are at their best, are ours, from where they are fastened: the measured ones are only in graphs |
| The short head of the biceps femoris: size, slope, fibres and tendon | Rajagopal and others 2016, as the rest. That it is at its best with the knee at 45 degrees, and that it has the hamstrings' lever there, are ours |
| Kneecap, 47 mm at 25 degrees | Arnold and others 2010 |
| Heel 43 to 56 mm, shin 29 to 45 mm, at rest | [Maganaris and others 2000](https://doi.org/10.1007/s004210000247), [Maganaris 2000](https://doi.org/10.1016/s0021-9290%2899%2900188-8) (neither read in full). A hard pull lifts both tendons a further 1 to 1.5 cm away, which is not in here |
| Top speeds, 12 fibre lengths a second and 6 for the soleus | [Song and Geyer 2015](https://doi.org/10.1113/JP270228), its table only (not read in full) |
| How pull falls with speed | Geyer and others 2003, as given by [Schumacher and Seyfarth 2017](https://doi.org/10.3389/fncom.2017.00108) (not read in full) |
| The levers between and beyond those, the hip flexors', and the calf's at the knee; the angles at which each is at its best length; how soon a pull falls off with length | Ours, set so that strength changes with angle as [Anderson and others 2007](https://doi.org/10.1016/j.jbiomech.2007.03.022) measured |
| Hip from the side: the middle seat muscle's lever 42 to 53 mm and the tensor of the thigh's sheath 38 to 47, in healthy women walking | [Song and others 2020](https://doi.org/10.1016/j.jbiomech.2020.109968) |
| The levers of the small seat muscle, and of all that bring the legs together | Ours, from where they are fastened. No measured figure was found |
| The waist: areas and levers beside the third bone of the lower back | Scans of 100 adults, [Anderson and others 2012](https://doi.org/10.1016/j.jbiomech.2011.10.004). The belly's front muscle has 90 mm, between theirs, which grows with fat, and 64 to 76 in [Raabe and Chaudhari 2016](https://doi.org/10.1016/j.jbiomech.2016.02.046) |
| 75.5 N for each square centimetre of the belly | [Burkhart and others 2017](https://doi.org/10.1002/jor.23630), what older men and women both needed to be as strong as they were. Others give 25 to 134 |
| 100 N for the back | The same paper's model before it was fitted to older people. It is a fit here too: at 75.5 younger people's backs came out a quarter weaker than measured |
| A woman's belly a third smaller than a man's of her size, and her back 17 parts in 100 | Anderson and others 2012, less what her lean already takes off |
| Fibres of the belly, and of the back | [Brown and others 2011](https://doi.org/10.1097/BRS.0b013e3181d12ed7); [Delp and others 2001](https://doi.org/10.1016/S0021-9290%2800%2900202-5) (not read in full) |
| The deep back: 23.9 square centimetres of fibres 57 mm long, at their best bowed 41 degrees | [Ward and others 2009](https://doi.org/10.2106/JBJS.G.01311). It is given half the area and twice the length, because each fibre passes about half of the joints; that half is ours |
| The back's lever loses a tenth by 45 degrees | [Jorgensen and others 2002](https://doi.org/10.1177/154193120204601312) |
| The belly's oblique muscles run at half a right angle; tendons and best angles at the waist | Ours |
| The arm's forces, fibres, tendons and slopes | [Saul and others 2015](https://doi.org/10.1080/10255842.2014.916698), whose forces were fitted to people's measured strength. The three that bend the elbow are given 85 parts in 100 of it here |
| The force of the lats, 930 N, and of teres major, 285 | Midway between Saul's 797 and 144 and the 1,060 and 425 of [Holzbaur and others 2005](https://doi.org/10.1007/s10439-005-3320-7). With Saul's an arm was pulled down too weakly, with the others a woman's too strongly |
| The shoulder's greatest and least levers and their angles, forward and sideways | Eight arms, [Ackland and others 2008](https://doi.org/10.1111/j.1469-7580.2008.00965.x) |
| The elbow's greatest levers (biceps 47 mm, brachialis 26, brachioradialis 77, triceps 23) and their means | Ten arms, [Murray and others 2000](https://doi.org/10.1016/s0021-9290%2800%2900051-8) |
| A woman's arms have less of her muscle than a man's have of his | [Miller and others 1993](https://doi.org/10.1007/BF00235103) (not read in full) |
| The lats' pull back, 40 mm behind the shoulder; the levers that turn the upper arm about its length | [Hik and Ackland 2019](https://doi.org/10.1111/joa.12903), a review. The lats' 40 is from twelve arms of about 59; eight of over 80 had 14. The chest's lever for turning in is ours, 14 mm where the review has 20 |
| A third of an arm's lift past 30 degrees is the shoulder blade's | Ackland and others 2008 |
| All levers across the chest, the biceps' and triceps' at the shoulder, those between the measured angles, and the angles at which each is at its best length | Ours. The chest has the greatest lever across, as [Kuechle and others 1997](https://doi.org/10.1016/s1058-2746%2897%2970049-1) found (not read in full), but no figure was found to hold it to |

How strong the arm comes out, beside people measured: the elbow, against 30 men and 24 women ([Frey-Law and others 2012](https://doi.org/10.1123/jab.28.6.726)), 42 to 83 newton metres where men have 45 to 63, and 25 to 50 where women have 25 to 32, so the elbow's benders are up to six tenths too strong half bent; the arm lifted forward, against 14 men ([Aronis and others 2026](https://doi.org/10.3390/jfmk11010020)), 56 to 92 where they have 52 to 77; lifted to the side, 64 for a man and 39 for a woman where 178 people had 61 and 38 ([Harbo and others 2012](https://doi.org/10.1007/s00421-011-1975-3)); a raised arm brought down in front while moving at 60 degrees a second, 69 where 116 men of about 20 had 87, spread 20 ([Lategan 2011](https://doi.org/10.3233/IES-2011-0392)), so still a fifth too weak; holding still, 77 where circus acrobats had only 54, spread 15 ([Huberman and others 2020](https://doi.org/10.21091/mppa.2020.3025), as [Kritzer and others 2024](https://doi.org/10.7717/peerj.16968) give it), and lifting forward is stronger still, though in three other studies pulling back was the strongest thing a shoulder does ([Mayer and others 1994](https://doi.org/10.1055/s-2007-1021105), [Shklar and Dvir 1995](https://doi.org/10.1016/0268-0033%2895%2900007-8), and Ivey and others 1985, abstracts only (not read in full)); brought down to the side while moving, a man of 53 has 86 and a woman of 52 has 54, where Harbo's 93 men and 85 women had 83 and 46; holding still, 77 where ten men and women had 68 ([Holzbaur and others 2007](https://doi.org/10.1016/j.jbiomech.2006.11.013), not read in full). Turned about its own length, `arm_roll_brawn(b)`: outwards 31 and inwards 59, where 19 men measured moving had 24 to 30 and 30 to 34 ([a study of 2015](https://doi.org/10.1589/jpts.27.1559)), so inwards is too strong.

The hip from the side: a leg pushed out, a man 136 newton metres and a woman 106, where 140 and 86 were measured ([Whiler and others 2017](https://doi.org/10.3138/ptc.2016-16)); brought in, 148 to 156 where twelve hockey players, whose skating trains exactly that, had 228 to 247 ([Welsh and others 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7015023/)).

The waist, beside six men and four women ([Cholewicki and others 2011](https://doi.org/10.1016/j.jelekin.2011.05.003)), in newton metres: bowing, a man 166 where they had 182 and a woman 98 where they had 96; straightening, 328 and 242 where they had 332 and 206; leaning, 228 and 135 where they had 194 and 136. That study does not say how far they were bowed; 20 degrees is ours. Well bowed, a man straightens with 330 and a woman with 230, where 56 men reached 465, spread 151, and 80 women 237 ([Graves and others 1990](https://doi.org/10.1097/00007632-199004000-00008), its abstract only (not read in full)). Bent back it falls off faster than theirs did, to four tenths rather than half. What a spine's ligaments and a braced belly add is not in here. Turning, his sides could give 120 if they pulled their hardest, where 18 people reached 54 ([Sheikhzadeh and others 2008](https://doi.org/10.1016/j.clinbiomech.2007.11.017)); people pull theirs only about half as hard as they can when they turn ([McGill 1991](https://doi.org/10.1002/jor.1100090112), its abstract only (not read in full)), so whoever makes a turn out of these should hold them to that.

According to PubMed, where most of these papers were found.

## Rules kept

- **Everybody is an adult.** Age is a type that cannot hold less than eighteen; `refused/` shows the compiler saying so.
- **Everybody is dressed.** `enter` is the only way into a picture and it dresses the body first. Skin under clothes is taken away, not hidden. `bare` takes off a shirt and nothing else: close shorts are cut from the body itself under the loose ones, a woman always has a sports bra, and there is no setting that leaves either off. A woman's chest is never given nipples.
- **Nobody real.** Faces are drawn by number. `Countenance.given` takes a face made elsewhere in Keel; this library has no way in for a photograph, a scan or marks from one. One like somebody real may only come through `FromLikeness` (`research/keel-image`, #1362), for an adult who agrees.
- [Keel's Acceptable Use Policy](../keel-k7/ACCEPTABLE-USE.md) applies.

## Checked

`research/keel-athletes/check.sh`, after `make native`:

| What | Result, native compiler |
|---|---|
| Six bodies, 1610 to 1980 mm and 55 to 104 kg | Each takes up the room its weight should, to within 3 percent, allowing for muscle being denser than water, and stands within 3.5 percent of its height (within 1 percent in these six) |
| A man of 1860 mm and 87 kg and a woman of 1690 mm and 62 kg, taped as players are | Thirteen girths, each within two standard deviations of a published mean: neck, chest, waist, hip, flexed arm, thigh and calf |
| A man's and a woman's neck, the head level and in six positions | From the root of the neck to the ear is 56 and 58 degrees up (published 50.0, spread 5.2), on the upright side. The muscle from behind the ear to the breastbone leans forward 13 and 12 degrees, where it was about 11 and 10; no published figure was found, so that one is judged by eye. The shoulders move by less than 2 mm, the neck keeps its girth to within 8 percent, and head, neck and shoulders stay one piece |
| A man's and a woman's chin | Its underside runs back 39 and 41 mm to the throat (published 40.5, spread 6.0) and meets it at 105 and 113 degrees (121.7, spread 13.9). It stands 33 and 35 mm clear of the neck when level, 15 and 14 bowed 40 degrees, 5 and 2 bowed 50 |
| Sixty invented men and sixty women | Picked in the shares the United States had at its census of 2000, as the survey is weighted: cheekbones, jaws, noses and mouths average within half a standard deviation of 3,997 people surveyed, and differ from each other by 0.6 to 1.5 times as much as theirs do ([Keel visage](../keel-visage/README.md) has the figures and source) |
| Heads asked to go too far | Stop within a degree of the published range |
| One body in ten poses | Keeps 98 to 101 percent of its volume and the length of its bones; 8 to 24 open edges in some 87,000 triangles, so the skin is very nearly but not quite closed |
| Shorts and a singlet carried into a drop punt | No point more than 2 mm inside the body; under 2 percent of threads stretched by more than a quarter |
| A man and a woman in shirt and shorts, carried into six poses | On their feet, shorts come through the shirt nowhere (1,083 places on the man and 1,142 on the woman with `clothes.off`); sitting, in 8 places on the man and nowhere on the woman (2,272 and 3,120). One corner of the shirt in thirteen is looked at: 473 and 116 of those are in an arm or a hand by 2 mm or more (976 and 274). No hem or cuff is torn (11 and 15 edges). Cloth meets skin in 10,549 and 9,097 places (59,020 and 53,802). Neither garment is taken for a skirt. 7 of 7 pass for each. No check dresses a woman in a bra under a shirt: that was looked at in pictures |
| A woman in a skirt, turning half round in half a second and then running | The hem swings from 235 mm out to 402 and is back at 203 a second later. 31 of its 16,524 corners at the most are in a thigh by 2 mm or more. Its threads are drawn out to 1.6 times their length for a moment, where a thigh lifts it. The light net (384 knots, not 864) hangs the same skirt within 34 mm on average in the worst picture. 6 of 6 pass |
| A woman of 1,596 mm and 87 kg in shirt and shorts, running, sitting and jumping | No edge of 9 million is pulled out past 40 mm; 2,958 were when single corners could still be taken for a sleeve |
| A leotard's shape over tights on one woman, standing, in a deep plié and with a leg up (`layered_checks`) | The tights come through in 0, 0 and 16 places (20, 61 and 208 without the rules) |
| Programs the compiler must refuse | 4 of 4 |

`programs/neck_checks`, which `check.sh` runs too, has 27 more:

| What | Result |
|---|---|
| Strength bowing, tipping back, leaning and turning, a man and a woman | All eight within two standard deviations of people measured. A man tips back with 36 newton metres where the mean is 52; a woman bows with 22 where it is 15 |
| A head flung from side to side | Reaches 720 degrees a second; people shaking theirs as hard as they can reach a median of 780 |
| Nobody minding it | Falls forward and hangs 55 degrees down; pulled about at random it never goes more than 8 degrees past its range |
| Jolted as a runner is | Nods through 4 degrees if minded, 58 if not |

The strengths are partly a fit: how hard a square centimetre of muscle pulls, and where the muscles at the back are fastened, were settled with them in view. The directions, the speed and the wry neck were not.

140 measurements in all. The girths are held to published means; the other limits were chosen here, not taken from a standard. The girths come from different sports (rugby backs, basketball and soccer professionals), because no full table for Australian football was found. The first limit tried for cloth, 5 percent of threads stretched by more than an eighth, was not met: 6 to 10 percent were. It was replaced by the one above and the waistband's elastic was left out of the count.

`programs/move_checks` has 140 more, on a man of 1860 mm and a woman of 1640 mm going through all seventeen movements a hundredth of a second at a time:

| What | Result |
|---|---|
| A foot that is down | Does not slip |
| Any foot | Never more than 5 mm into the ground |
| Hands and what they hold | Never more than 10 mm apart |
| Bones | Keep their length |
| Somebody 0.6 seconds in the air | Rises 421 mm; a stone would rise 441 |

`programs/body_checks` has 17 on what makes a body somebody's own:

| What | Result |
|---|---|
| Twelve people from their numbers | The same skin and veins every time, other veins for another number, a navel each, no two skins alike |
| 200 people | 49 show their abs, 43 the teeth of the serratus and 115 neither |
| Two lean women, a heavy woman and a lean man without a shirt | Skin under the top and the close shorts never stands as high as the cloth does |
| Calves trained by a quarter | Calves grow; arms and chest stay as they were |
| The shoulder blade, a man and a woman | It turns 49 degrees from arms down to arms up and 23 to level; its tip goes from 77 mm from the spine to 110 |
| The shoulder blade of somebody carried | Nothing moves in the pose they were made in; the lower half of the hollow along it goes from 12 mm further out than the upper to 65 on a man as the arms go up; lowered again, all is as it was |
| A straight arm swung up by the side, by the front and between, to 160 degrees | The upper arm turns about itself by 3 degrees at most for one of lift. It used to turn right over as it passed level, which tore the skin of a carried shoulder |
| The 70 rounded pieces, a man and a woman | No skin comes through them but on the hands. They stand off the middle bones of the fingers by 1.8 mm at most, the palm by about 14 mm and the trunk by up to 110 mm. Carried into a run, 2 places in a thousand come through by more than 6 mm, 12 mm at worst |

`programs/vein_checks` has 11 and `programs/wrist_checks` 16:

| What | Result |
|---|---|
| Veins of 800 arms | None turns back, all end in another or go deep, at most 10 in some 9,000 cross, no two arms alike |
| How the two great veins join at the elbow | A slanting vein in 57 arms of 100, a fork 15, nothing 15, crossing over 10 (measured 57, 17, 14 and 10) |
| How far one stays up at the skin | 120 mm at most, in 400 arms |
| A wrist straight, and bent four ways, a man and a woman | The forearm above it thickens by no more than 4 mm. Before, a hand bent back pushed a ball out of the front |
| Skin of arm, wrist and hand together | No gap, and under 3 percent of it twice |

`programs/fat_checks` has 22 on fat:

| What | Result |
|---|---|
| Eight people of 51 to 128 kg, not athletes | Waist, hip, thigh and calf within 9 percent, and arm within 10, of the average person of that sex, age, height and weight. Before, a heavy waist was up to 25 cm too big and a heavy calf 6 to 8 cm too thin |
| A man and a woman of one height and weight | His waist is 0.94 of his hips, hers 0.84 of hers |
| The hips of three full women, 77 to 108 kg | Widest 20 to 40 mm below the hip joints, and nowhere widening by more than 8 mm in 20. Before, they widened by 17 mm in 20 just below the waist and stood out in a shelf. How low the widest place lies is set by eye |
| Somebody standing still | Nothing sways, and what hangs is where it was put |
| At a jog | The pull a belly feels changes by four tenths of the ground's; three seconds later nothing is left of it. A woman's chest, in a bra, feels a third of what a bare man's does |
| 25 pictures a second or 50 | The same sway, to 3 percent |
| A ballerina's calf | 336 mm round (ten of the Cuban National Ballet, 336, spread 13), and 351 on her toes |

`programs/build_checks` has 23 on whole lists of players, twelve women of 1692 mm and 62 kg with a build each:

| What | Found |
|---|---|
| The average of the twelve, against 173 women of the Italian first division | Waist 694 mm (692), hips 944 (940), flexed arm 282 (280), thigh 539 (536), calf 363 (359) |
| From one to the next | Girths differ by 10 to 20 mm at one weight; real players, who differ in weight too, by 20 to 48 |
| Where fat sits | Waist against hips runs from about 0.68 to 0.74: some carry it high, some low |
| Three hundred on paper | Fat from the least a woman player is given to twice the average; fewer than one in sixteen at the least |
| Against a ballerina | Thigh, hips and arm all much rounder |
| Women and men of the Cuban National Ballet and the Bolshoi school | Thigh and calf within about 12 mm of the average measured |
| Thighs of a ballerina, a man who dances, a footballer, a strong man and a woman in the street | Never wider lower down: 340, 378, 365, 397 and 366 mm just above the knee and 310, 336, 339, 370 and 352 at it |

`programs/bysport_checks` has 33 on the players of twelve sports. Where players were measured, the girths of limbs and hips agree with them, to a few millimetres, but for road cyclists' hips, 1 cm too big round even with hip joints set 10 mm nearer each other than most men's, which is ours. Waists come out 1 to 6 cm slimmer than most of those players'. No two of a list are alike, and a sprinter's thigh is 64 mm bigger round than a distance runner's.

`programs/breath_checks` has 36 and `programs/lung_checks` 21 on breathing:

| What | Result |
|---|---|
| Lungs of a man and a woman of 25 and a man of 55, full, at rest and emptied | Within one standard deviation of 5,371 Austrians |
| Breathing in for ever, or blowing till nothing comes | Stops at what there is room for, and at what was there |
| At rest | 15 breaths a minute, 0.6 litres each |
| From emptied to full, round the end of the breastbone and under the arms | A man widens 65 and 49 mm (measured 71 and 59, spread 19); a woman 60 and 40 (57 and 45, spread 16) |
| The room the body takes up | Grows by what was breathed in and shrinks by what was breathed out, to within a tenth |
| Carried by their bones, full and emptied | The skin of the trunk within 0.9 mm of the clay; 7.5 and 3.8 if it did not breathe |
| The hardest a man and a woman blow and draw, at nine fillings | Within 12 percent of 48 adults measured, and within 20 for drawing with nearly full lungs |
| A quiet note, 3,000 Pa and 200 ml a second | Lasts 23.6 seconds; muscle holds it back at first and pushes at the end |
| A quick breath of 1.5 litres | A third of a second for a man, four tenths for a woman |

`programs/layer_checks` has 37 on muscle, fat and skin as three layers, on eight builds from judo athletes to people with obesity:

| What | Result |
|---|---|
| Fat at 12 places (11 on a woman, whose breast is held to no thickness) | Within 3 parts in 10, or 2.5 mm, of the figure wanted; on athletes eight of those figures were measured on people, on the others three or four |
| Muscle beneath the skin | Nowhere through it |
| Every named muscle and bone | Found on both sides, and alike |
| Which muscle is uppermost at 32 places on each side, on arms and legs | The one any anatomy has there, on all eight builds |
| Fat inside the belly, by age | 62 to 154 square cm in men from 25 to 65, 28 to 120 in women; more in heavier people |
| Waists at 20, 35, 50 and 65 | Within 7.5 percent of measured people's |

`programs/swell_checks` has 17 on muscles that work and on people carried by their bones:

| What | Result |
|---|---|
| Standing easy | Every muscle within 8 percent of how full it was made |
| On the toes, arms bent with hands shut, sitting | The right muscles bunch and the ones across from them thin |
| One calf at a full pull | It stands out, and nothing else does |
| The arms pulled down hard | The broad muscles of the back stand out, and nothing else does; on somebody carried by their bones too, to under a millimetre |
| Carried by their bones | Nearer the clay with the bulge than without: calves on the toes, bent arms, thighs sitting, legs running; most in the calves |
| A heavy woman jolted, then left alone | Her belly drops and swings, her head does not give, and within two and a half seconds she is still |

`programs/brawn_checks` has 58 on what each muscle of the leg, hip, waist and arm can do. A man of 1748 mm and 73 kg and a woman of 1606 mm and 62 kg, both 20, turn each joint as hard as they can at four angles. The people measured are the mean of men and women of 18 to 25 (Anderson and others 2007):

| Joint | Here, beside people measured |
|---|---|
| Hip, leg back | 93 to 144 parts in 100 |
| Hip, leg forward | 64 to 86 |
| Knee straightened | 121 to 177; strongest at the right angle, too strong when nearly straight |
| Knee bent | 89 to 121 |
| Toes up | 122 to 158 |
| Toes down | 172 to 240. Too strong for that machine, on purpose: other studies found men half as strong again as this one, and running turns the ankle harder than people manage on a machine |

1,629 measurements in all, counting those on movement, training and holding things. The girths are held to published means; the other limits were chosen here, not taken from a standard. The girths come from different sports (rugby backs, basketball and soccer professionals), because no full table for Australian football was found. The first limit tried for cloth, 5 percent of threads stretched by more than an eighth, was not met: 6 to 10 percent were. It was replaced by the one above and the waistband's elastic was left out of the count.

## Held to surveys

On 28 December 2026 whole finished heads, with their skin and hair on, were measured as surveys measure people: 120 before anything was changed, and 30 after, two from each part of the world. Foreheads were
5 to 11 mm too tall, faces 12 mm too long and skulls 10 mm too narrow, everybody's. Looking at pictures had not shown it. Men and then women, mm; the spread, one standard deviation, is in brackets.

| Measure | Before | Now | 3,997 people at work in the United States |
|---|---|---|---|
| Skull, breadth | 143.9 / 136.1 | 152.2 / 147.7 | 153.0 (6.0) / 146.8 (5.6) |
| Skull, length | 201.0 / 190.0 | 198.6 / 190.4 | 197.3 (7.4) / 187.5 (7.2) |
| Skull, round | 565 / 536 | 569.8 / 548.7 | 575.7 (17.1) / 554.9 (17.8) |
| Root of the nose to the chin | 135.0 / 126.6 | 123.0 / 114.8 | 122.7 (7.0) / 113.4 (6.1) |
| Nose, height | 59.6 / 56.4 | 52.0 / 50.9 | 52.0 (4.1) / 48.2 (3.8) |
| Nose, how far it stands out | 22.5 / 22.1 | 20.9 / 20.4 | 21.1 (2.7) / 19.8 (2.7) |
| Nose, breadth | 37.2 / 33.3 | 36.6 / 33.7 | 36.6 (4.1) / 33.2 (3.9) |
| Mouth, breadth | 48.4 / 47.1 | 50.9 / 48.1 | 51.1 (4.2) / 48.0 (4.0) |
| Cheekbones, breadth | 141.0 / 134.6 | 143.9 / 134.4 | 143.5 (6.9) / 135.1 (6.5) |
| Between the pupils | 60.3 / 58.7 | 64.3 / 61.3 | 64.5 (3.6) / 61.9 (3.5) |

`programs/survey.cap`, which `check.sh` runs on sixteen people, requires each average in that table to lie within one standard deviation of theirs. Other surveys took what follows, of fewer people, and they
differ from each other, so these are printed and not judged. Ears were measured apart, from the side, to within some 2 mm:

| Measure | Before | Now | Published |
|---|---|---|---|
| Between the brows to the hairline | 67.5 / 66.9 | 60.9 / 54.4 | Kenyans 61.4 / 55.4; white North Americans 57.0 / 52.7; Saudis 63.6 / 63.3 |
| Root of the nose to the hairline | 78.4 / 78.4 | 72.1 / 67.9 | Kenyans 72.2 / 67.5; white North Americans 67.1 / 63.0 |
| Base of the nose to the chin | 77.6 / 72.2 | 73.2 / 65.9 | Kenyans 76.4 / 69.5; white North Americans 72.6 / 64.3 |
| Base of the nose to the red of the lip | 9.9 / 11.8 | 15.2 / 13.6 | Spaniards 15.5 / 13.5 |
| Jaw, corner to corner, half way between marks 58 and 172 | not measured there | 119.4 / 108.3 | United States 120.4 / 110.1; Spaniards 113.5 / 107.6; Kenyans 106.6 / 96.8; white North Americans 105.6 / 94.5 |
| Between the eyes | 34.2 / 32.9 | 36.0 / 33.5 | 31.4 to 38.5, by group |
| Outer corner to outer corner | 95.9 / 93.7 | 95.1 / 91.9 | Kenyans 98.2 / 94.4; white North Americans 91.2 / 87.8; south Indians 97.2 / 91.8 |
| An eye, how far it opens | 11.5 / 12.3 | 10.3 / 11.0 | south Indians 11.1 / 11.5 |
| Ear, length, on eight people | 54.8 / 50.3 | 60.0 / 54.8 | Nepalese 59.3 / 55.6; Swiss, 60 years old on average, 69.1 / 64.4 |

Bodies, a man of 1754 mm and 78 kg and a woman of 1625 mm and 63 kg:

| Measure | Before | Now | Published |
|---|---|---|---|
| Bare foot, length | 267 / not measured | 263 / 246 | Australians 273.4 (13.6) / 245.6 (12.1) |
| Bare foot, breadth at the ball | 78 / not measured | 103 / 97 | Australians 103.6 (6.3) / 92.8 (5.5) |

Shoes grew with the feet: 286 mm long and 108 at the ball for that man.

What this does not show. Averages are held, not every pairing of measures. Women's jaws are as broad as Kenyan and white North American women's and narrower than the other two surveys'. The published figures were read
through automatic summaries of the papers, not copied by hand from their pages. Where a survey of a place exists it was used for that place's faces; for most places there is none of every measure.

## Known limits

- **Not yet indistinguishable from photographs.** At the size of a whole figure they can pass at a glance. Close to, hair gives it away first: its shine lies in patches, and loose hair is too thick. Then skin with too little shine, and cloth without seams.
- **The ponytail is a copy.** `lib/tail`, the ponytail equation of Goldstein, Warren and Ball (2012), is Keel's hair library's own file (#1279).
- **Slow.** On one processor core, through the C back end, with two running at once, a person takes three to four minutes to make and one to six to photograph at 880 by 1100 with 32 samples. The shared head has since been made to sculpt in well under half the time (a head alone, 46 seconds before and 18 after, three at once); the whole person has not been timed again. The native compiler's code is slower. Not for live display.
- **Cloth.** Folds of one garment still cross each other, between the legs of a pair of shorts above all, and in up to one and a half times as many places as without the rules; it does not show at the size of a whole figure. Close under an arm, cloth still meets skin, and with hands on hips a shirt is still in the forearms and hands at a few hundred corners. With both arms up, the cloth in front of the shoulders stands off in a flap. Two skirts, or a skirt and the arm beside it, don't feel each other. The first build of a dressed person's rules takes about 5 seconds, and each pose 1.3 seconds in a skirt and shirt (built with `gcc -O2`), so a long film feels it. The leg of a heavy person's shorts does not yet hang from a raised thigh, for the rule asks for some cloth between the legs that goes with one of them alone: it stands off like a pipe.
- **Breath.** Ribs move as one and not each on its own joint. How far each part of the trunk goes was fitted to girths and volumes, not to a scan. How fast air can be drawn in is by eye, talking and sniffing are not made, and nostrils and throat do not move.
- **Footballers.** Their girths come from one Italian study and their heights and weights from one Australian club; how fat and muscle spread between players is our estimate. No photograph or film of real players was used.
- **Fat and muscle.** Very heavy men's hips come out 4 to 7 percent too big round, and the waists of heavy people of either sex 4 to 8 percent. Calves of slight people come out 5 to 7 percent too thin. How far soft parts hang and sway is set by eye. A woman always wears at least a bra, and it is taken to let through about a third of a jolt; no other clothes hold anything yet. People carried by their bones bulge and sway. Muscles answer to how hard they pull only if a program says how hard, and how much more they then stand out is set by eye.
- **Layers.** Fat under the skin adds up to less than people of that weight usually carry, partly because skin itself is not counted and partly because places between those measured are our estimate. Muscles are uppermost ones only. On arms and legs they are held to the order ordinary anatomy gives, as we know it and not from a scan or an atlas; on the trunk they are laid by eye. The picture of the belly cut across shows bowels and spine as plain shapes. Photographed people do not use the layers yet, beyond the waist.
- **Muscle under a shirt is not seen through it,** and loose shorts gather into too many even pleats.
- **Hands are posed, not worked by their muscles.** For a hand that must hold a weight, use `research/keel-hands` itself. At the distance of a whole figure their finest creases cannot be seen, and are made all the same.
- **No film of a dressed person yet.** Bodies move through time and `Athlete` can carry its clothes from one moment to the next, but that has not been tried, and only single moments have been photographed.
- **Movements are written by eye.** No player was filmed or measured, and the speeds of feet, hands and bats have not been held against published ones: a man's foot meets a football at about 14 metres a second here. A movement is forward and right-handed, with no tackling, dodging, diving, tactics or answer to where a ball really is.
- **Missing skills**, among them: goalkeeping, wicket-keeping and fielding, pulls and cuts, backhands and volleys, digs and sets, kick-ins and ruck work, dribbling a soccer or hockey ball, pitching, and putting. The basketball dribble and bouncing a football are still poses.
- **Batters** here wear a cloth cap, not a helmet.
- **The neck's shares are fixed.** Its muscles turn three angles, and how those are spread over the joints is given (`lib/rig`), so a chin cannot be tucked in or thrust forward. Holding a head near the end of its turn takes more effort than it should.
- **Shapes and colours are judged by eye**, against ordinary anatomy. Weight, height and girths are what is measured. The muscles are placed for their effect on the skin and no anatomist has checked them.
- Poses are written by hand from general knowledge of each game. No coach or player has looked at them.
- Cloth does not feel itself, and shoes do not crease. Numbers on jumpers are plain block figures.
- `lib/camera` repeats methods of keel-furniture's `darkroom` and #1222's renderer. They should become one library.
- Nothing is proved in HOL, none of this is in CI, and the repository's full suite was not run.

## Sources

- Faces: MediaPipe's canonical face mesh (Google, Apache License 2.0); C. Loop, *Smooth subdivision surfaces based on triangles* (1987); Keel's face library, #1289, and the sources it names, among them P. Ekman and W. Friesen, *Facial Action Coding System* (1978).
- S. F. F. Gibson, *Constrained elastic surface nets* (1998). M. Macklin, M. Müller and N. Chentanez, *XPBD* (2016). G. M. Chaikin, *An algorithm for high speed curve generation* (1974).
- J. T. Kajiya and T. L. Kay, *Rendering fur with three dimensional textures* (1989). S. R. Marschner and others, *Light scattering from human hair fibers* (2003). H. W. Jensen and others, *A practical model for subsurface light transport* (2001).
- Girths: D. F. Hamilton and D. Gatherer, 27 rugby union professionals ([PMC4130114](https://pmc.ncbi.nlm.nih.gov/articles/PMC4130114)); K. Gryko and others, 35 basketball professionals ([PMC5969204](https://pmc.ncbi.nlm.nih.gov/articles/PMC5969204)); ISAK standards for 184 male and 173 female soccer players ([PMC10975034](https://pmc.ncbi.nlm.nih.gov/articles/PMC10975034)). Heights and weights in the football pictures are near those of McCaskie and others for AFL and AFLW squads ([doi 10.1186/s13102-022-00561-8](https://doi.org/10.1186/s13102-022-00561-8)). Density after W. E. Siri (1961).
- Fat: girths for a body's size, sex and age, S. B. Heymsfield and others, *Nutrition & Metabolism* 5:24 (2008) ([doi 10.1186/1743-7075-5-24](https://doi.org/10.1186/1743-7075-5-24)), agreeing within about 2 cm at hip and arm with the means of the US survey of 2021 to 2023 ([CDC 174595](https://stacks.cdc.gov/view/cdc/174595)); how thick fat is at each place, by ultrasound ([PMC11869708](https://pmc.ncbi.nlm.nih.gov/articles/PMC11869708)); breasts two to three times as large on heavy women, C. E. Coltman, J. R. Steele and D. E. McGhee, *Ergonomics* 60 (2017), abstract only. The papers were read through an automatic summary of their text, so check a number there before reusing it.
- Fat in layers, all found with PubMed: ultrasound at eight places on 42 judo athletes ([doi 10.1111/sms.13508](https://doi.org/10.1111/sms.13508)), and where those places are ([doi 10.1136/bjsports-2015-095641](https://doi.org/10.1136/bjsports-2015-095641)); some 1,900 Italian adults by weight ([doi 10.1186/s12967-025-06159-1](https://doi.org/10.1186/s12967-025-06159-1)); fat inside the belly, 1,787 adults by scan ([doi 10.3389/fnut.2022.871697](https://doi.org/10.3389/fnut.2022.871697)).
- Skin's colour: two layers by Kubelka and Munk, with S. Jacques' figures for [melanin and scattering](https://omlc.org/news/jan98/skinoptics.html) and S. Prahl's for [haemoglobin](https://omlc.org/spectra/hemoglobin/summary.html). Held against people measured by K. Xiao and others 2017 ([doi 10.1111/srt.12295](https://doi.org/10.1111/srt.12295)) for the lighter skins only; the darker five of its nine rows have been held against nobody yet.
- Lungs, all found with PubMed: how much they hold, 5,371 healthy Austrians (Mraz and others 2024, [doi 10.1186/s12931-024-02782-6](https://doi.org/10.1186/s12931-024-02782-6)); how far a chest widens, 53 adults with a tape (Debouche and others 2016, [doi 10.1016/j.jmpt.2016.05.004](https://doi.org/10.1016/j.jmpt.2016.05.004)); the shares of ribs and belly in a quiet breath, 83 adults (Mendes and others 2020, [doi 10.1016/j.bjpt.2019.02.007](https://doi.org/10.1016/j.bjpt.2019.02.007)); breaths a minute sitting (Kaneko and Horie 2012, [doi 10.4187/respcare.01655](https://doi.org/10.4187/respcare.01655), abstract only); the hardest people blow and draw at each filling, 48 adults (Lausted and others 2006, [doi 10.1186/1475-925X-5-29](https://doi.org/10.1186/1475-925X-5-29)). The spring of the chest, 4,000 Pa full and -2,000 emptied, is read off the curve in Zhang 2016 ([doi 10.1016/j.jvoice.2015.09.015](https://doi.org/10.1016/j.jvoice.2015.09.015)), through an automatic summary.
- Women footballers, found with PubMed: the girths of 173 players of the Italian first division (2024, [doi 10.3390/sports12030069](https://doi.org/10.3390/sports12030069)). Height, weight and fat of 22 players of one Australian football club (2022, [doi 10.3389/fspor.2022.963946](https://doi.org/10.3389/fspor.2022.963946)).
- Ballet dancers: ten women of the Cuban National Ballet (apunts.org, 13135384) and thirty Croatian professionals (hrcak.srce.hr, file 44645). The Cuban paper's English table, as we could read it, gives 33.6 cm as a "maximum thigh" under a mid-thigh of 48.1; we take it for the calf. The Croatian calves are 34.2 and 34.9 cm on women some 4 kg heavier.
- More dancers: Ferrari and others, *Collegium Antropologicum* (2013), seven women and six men of the Bolshoi school (hrcak.srce.hr, 102455). The largest head of the thigh's front muscle a third of the way up the bone is the inner one, found with PubMed ([doi 10.1016/j.joca.2014.06.002](https://doi.org/10.1016/j.joca.2014.06.002)).
- Players by sport: women in soccer as above; swimmers and others in *Journal of Human Sport and Exercise* (2022, [doi 10.14198/jhse.2022.171.14](https://doi.org/10.14198/jhse.2022.171.14)); basketball ([doi 10.3390/sports6010009](https://doi.org/10.3390/sports6010009), PMC4519226); runners ([doi 10.1038/s41598-023-45064-9](https://doi.org/10.1038/s41598-023-45064-9), hrcak 42790 and 245536); gymnasts (periodicos.ufsc.br, 3932); women in water polo (Martínez, 2015); 13 men and 11 women who row traditional boats at national level ([PMC8345353](https://pmc.ncbi.nlm.nih.gov/articles/PMC8345353)); the waist against the chest of 89 elite swimmers, men and women together ([PeerJ 14635](https://peerj.com/articles/14635)); chests, shoulders and hips of thirty-three men who swim (*Central European Journal of Sport Sciences and Medicine* 3(3), 2013, [article 190](https://wnus.usz.edu.pl/cejssm/file/article/download/190.pdf); its numbers came as a summary of the page); women who swim: waist and hips of thirty of Poland's best ([doi 10.1371/journal.pone.0339041](https://doi.org/10.1371/journal.pone.0339041), PMC12711078, found through PubMed), and arm, thigh and calf of the seven best placed of 28 ([doi 10.1002/hsr2.73375](https://doi.org/10.1002/hsr2.73375), PMC13653321, found through PubMed; its hips are far too small to be hips and are not used); road cyclists (*Applied Sciences* 13(1), 224, whose waist and hip labels are swapped). Size of single muscles in sprinters ([doi 10.1249/MSS.0000000000002522](https://doi.org/10.1249/MSS.0000000000002522)).
- Necks: girth of 8 women who play university football ([PMC5349392](https://pmc.ncbi.nlm.nih.gov/articles/PMC5349392)); the angle from neck to ear, 98 young adults standing ([PMC11042887](https://pmc.ncbi.nlm.nih.gov/articles/PMC11042887)); the upper neck's share of a turn ([PMC6467451](https://pmc.ncbi.nlm.nih.gov/articles/PMC6467451)); how far a neck goes, Celik and others (2023), as given in Keel's medical library (#1223), not read again here.
- Chins: 3 measures of Nepalese adults ([Orthodontic Journal of Nepal](https://nepjol.info/index.php/OJN/article/view/51048/40642)); how a bend is shared, a review ([doi 10.1007/s10439-022-03088-8](https://link.springer.com/article/10.1007/s10439-022-03088-8)).
- Neck muscles: sizes are means of three dissections, a thesis at [TU Delft](https://repository.tudelft.nl/file/File_4a728663-2c15-4f98-9f68-65579c3d7fe5) which also gives Kamibayashi and Richmond's (1998), and the men of [PMC10273350](https://pmc.ncbi.nlm.nih.gov/articles/PMC10273350); fibre lengths are the thesis's; women's volume against men's, [PMC3648672](https://pmc.ncbi.nlm.nih.gov/articles/PMC3648672). Strength: Vasavada, Li and Delp, *Spine* 26 (2001). A head's inertia: 21 heads ([TRID 185516](https://trid.trb.org/View/185516)). Its speed: 20 people ([doi 10.1007/BF00247595](https://link.springer.com/doi/10.1007/BF00247595)). Sharing effort: Crowninshield and Brand (1981); the smoothest path: Flash and Hogan (1985); both from general knowledge, not read again here.
- Veins of the arm: how they join at the elbow, 1,602 people (Melaku and others 2022, [doi 10.5115/acb.21.217](https://doi.org/10.5115/acb.21.217)) and 800 more (*Anatomy Journal of Africa* 7(2), 2018); the forearm, 300 arms, Anatomy Atlases; how wide, 12 adults ([doi 10.1016/j.artres.2009.10.127](https://doi.org/10.1016/j.artres.2009.10.127)). How long each shows is judged from photographs. One person in seven here lacks the long tendon in the middle of the wrist. That share is our estimate: according to PubMed, a review found that it differs with how it is tested (Pękala and others 2017, [doi 10.1016/j.bjps.2017.08.002](https://doi.org/10.1016/j.bjps.2017.08.002), abstract only).
- Heads and faces of 3,997 people at work: Z. Zhuang and B. Bradtmiller (2005), table VI ([NIOSH](https://stacks.cdc.gov/view/cdc/190020/cdc_190020_DS1.pdf)). Kenyans beside white North Americans: Virdi and others 2019 ([article](https://www.springermedizin.de/normative-anthropometry-and-proportions-of-the-kenyan-african-fa/16501568)). A hundred adults of southern Spain ([PMC6714104](https://pmc.ncbi.nlm.nih.gov/articles/PMC6714104)). Between the eyes, 22,638 people of many studies ([PMC9029890](https://pmc.ncbi.nlm.nih.gov/articles/PMC9029890)). Eyes of 300 south Indians ([PMC3482776](https://pmc.ncbi.nlm.nih.gov/articles/PMC3482776)). Foreheads of 297 people of Jazan ([Open Dentistry Journal](https://www.opendentistryjournal.com/VOLUME/20/ELOCATOR/e18742106428778/FULLTEXT/)).
- Ears: Nepalese adults ([PMC7580430](https://pmc.ncbi.nlm.nih.gov/articles/PMC7580430)); 671 Swiss adults by CT, found with PubMed (Schulz and others 2024, [doi 10.4329/wjr.v16.i12.760](https://doi.org/10.4329/wjr.v16.i12.760)).
- Feet by country, Australia's among them: [Health Scope](https://brieflands.com/journals/healthscope/articles/14063).
- Lengths of limbs as shares of height follow R. Drillis and R. Contini, *Body segment parameters* (1966), rounded.
- On their feet, those marked * found with PubMed: standing, Błaszczyk and Beck 2023* ([doi 10.5114/jhk/159452](https://doi.org/10.5114/jhk/159452)) and Yamamoto and others 2015* ([doi 10.14814/phy2.12329](https://doi.org/10.14814/phy2.12329)); standing for long, Duarte and Zatsiorsky 1999; the first step, Mille, Simoneau and Rogers 2014* ([doi 10.1152/jn.00436.2014](https://doi.org/10.1152/jn.00436.2014)); where feet go, Bruijn and van Dieën 2018* ([doi 10.1098/rsif.2017.0816](https://doi.org/10.1098/rsif.2017.0816)); turning, Khobkhun and others 2021 ([doi 10.3390/s21082827](https://doi.org/10.3390/s21082827)); stopping, *Applied Sciences* 13(12) 7323, 2023 ([article](https://www.mdpi.com/2076-3417/13/12/7323)).
