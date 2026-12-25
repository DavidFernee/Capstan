# Keel face library

**Status:** research prototype. Not medical, and not a tool for judging what a real person feels.

A grown human face that feels, drawn wholly in Capstan: no shader, graphics card, imported mesh, photograph or third-party code.

![Two hundred and eight invented people](crowd.jpg)

*`anybody(0)` to `anybody(207)`, as they came: none left out, none touched. Every whole number is somebody else.*

![An invented woman, smiling](woman.jpg)

![Twelve invented people](people.jpg)

*Twelve invented people, from 23 to 76, each feeling something. One sculpture throughout: only its numbers differ.*

![The same joy and the same surprise, on four faces that show different amounts](manner.jpg)

*Top, the same joy; bottom, the same surprise. From left to right the four show 24, 42, 72 and 125 hundredths of what they feel.*

![At rest, happiness, sadness, anger; fear, surprise, disgust, laughter](feelings.jpg)

*One woman. Top: at rest, happiness, sadness, anger. Bottom: fear, surprise, disgust, laughter.*

![An invented man of 69 who has worked in the sun](fisherman.jpg)

## Make people

`lib/folk` turns a number into somebody, always the same somebody:

```java
Looks_ a=anybody(4711);                                   // from anywhere at all
Looks_ b=person(4711).from(SOUTH_ASIA).woman().aged(34).cheeks(HIGH_CHEEKS).jaw(POINTED_JAW).done();
Looks_ c=person(12).mixed(POLYNESIA,EUROPE_NORTH).man().hair(COILED,20).done();
Scene s=sitting(b,shown(b,HAPPY),9);                      // smiling, in the studio
```

What is not asked for is left to chance, and asking for one thing changes that and little else.

| To choose | Write |
|---|---|
| Where their people are from | `from(EAST_AFRICA)`, one of fifteen parts of the world, or `mixed(a,b)` |
| Cheekbones | `cheeks(...)`: `LOW_CHEEKS` `HIGH_CHEEKS` `WIDE_CHEEKS` `FLAT_CHEEKS` `SHARP_CHEEKS` `FULL_CHEEKS` |
| Jaw | `jaw(...)`: `ROUND_JAW` `SQUARE_JAW` `POINTED_JAW` `LONG_JAW` `WIDE_JAW` `NARROW_JAW` `SOFT_JAW` `STRONG_JAW` |
| Nose | `nose(...)`: `BROAD_NOSE` `NARROW_NOSE` `ARCHED_NOSE` `SCOOPED_NOSE` `LONG_NOSE` `SMALL_NOSE` `LOW_NOSE` |
| Neck | `neck(...)`: `SLENDER_NECK` `THICK_NECK` `LONG_NECK` `SHORT_NECK` `STRONG_NECK`, the last with heavy trapezius muscles |
| Ears | everybody has a pair of their own already; `ears(...)` leans them: `JOINED_LOBES` `FREE_LOBES` `LONG_LOBES` `POINTED_EARS` `STANDING_EARS` `SMALL_EARS` `LARGE_EARS` |
| Eyes and lips | `eyes(...)`: `HOODED_EYES` `DEEP_EYES` `ROUND_EYES` `NARROW_EYES` `FOLDED_EYES` `UPTURNED_EYES`; `lips(...)`: `FULL_LIPS` `THIN_LIPS` `WIDE_LIPS` `BOWED_LIPS` |
| Hair | `hair(style,millimetres)`: `SHAVEN` `CROPPED` `TIED_BACK` `COILED` `FALLING` `BRAIDED` `ROWS` |
| The rest | `woman()` `man()` `aged(years)` `skin(melanin)`; then any number in `lib/looks` by hand |

![Cheekbones, jaws and necks](features.jpg)

*One woman, in bare clay, with nothing changed but her bones. As chance made her, then cheekbones low, high, wide, flat; sharp, full, then jaw round, square, pointed; long, wide, narrow, soft, strong. Last row, one man: neck slender, thick, long, short, strong.*

![A thousand heads in bare clay](thousand.jpg)

*A thousand people without colour or hair, so that only shape tells them apart.*

![Twenty-four people's ears](ears.jpg)

*Twenty-four people's left ears. Nobody shares one.*

**Ears.** Whoever is made is given two ears of their own, from their number: 22 numbers to each, for the rim, the fold inside it and its fork, the bowl, the two flaps and the notch between them, and a lobe that hangs free or joins the cheek. The left and right are kin, not copies. They stay the same whatever else is asked for, but for growing a little with age. A test sets the 6,000 ears of 3,000 people against each other and fails if any two people's come close; two more look for gaps in the skin, from the side and from in front. They are for making people up, not for telling real people apart.

```java
Looks_ a=person(4711).ears(JOINED_LOBES).done();          // their own ears still, with the lobes joined
a.left.knob=70;                                           // and, by hand, a marked Darwin's point on one
```

**What a place means here.** It moves the middle of a few numbers. Skin apart, people from one place differ among themselves more than places differ from each other, so every place has broad noses and narrow, high cheekbones and low. The names are of parts of the world, not kinds of people. **Nothing here can tell where a real person is from, and it must not be used to try.**

**What is measured.** The breadth of face, jaw, nose and mouth, and the length of the head, for women and men, and how much each varies, are set by a survey of 3,997 people at work in the United States. A test measures forty of the invented and fails if their averages stray. The survey also gives noses 7.6 mm broader and 2.3 mm shallower, and mouths 3.7 mm wider, in African American than in white workers, and that is used. **All else about places is by eye.**

Any whole number from 0 to a thousand million should do: a test makes six hundred, near and far, each feeling something. `programs/survey` measures any number of them; `programs/list` says who they are.

## What makes one face another

`lib/looks` holds it all as numbers, nothing by default:

- **Shape:** 57 of them. The nose's width, length, reach, hump or scoop, tip, root and lean; the jaw's width, depth and squareness; the chin and its cleft; the ridge, height, arch, tilt, thickness and gap of the brows; the size, turn and lobes of the ears; eyes, cheekbones, flesh, neck, forehead and lips.
- **Life:** age, sun, smoke, tiredness, and whether the face has mostly smiled or frowned. Skin folds sooner with sun and smoke and later with more pigment; flesh loosens after it folds; ears and noses go on growing. A face keeps the creases it has made most often: past 55 they deepen quickly, and the ends of the mouth at rest sit a little higher in those who have smiled than in those who have frowned.
- **Skin:** pigment, oil or dryness, freckles, ruddiness, fineness.
- **Hair:** shaven, cropped, tied back, coiled, falling, braided (plaits, twists or locs) or in rows flat to the head; length, wave or ringlets, a fade, fringe, parting, greying, how far it has receded, beard.
- **Manner:** how much of a feeling shows, whether more in the brow or the mouth, how lopsided, and how hard it is held in.

```java
Looks_ w=plain_woman(45);                      // or plain_looks(45): averages to start from, every one of which may be changed
w.shape.hump=16;w.shape.ear_size=8;w.life.sun=60;w.life.frowns=70;
w.mane.style=FALLING;w.mane.long_=310;w.manner.shows=60;
Scene s=sitting(w,shown(w,SAD),9);
```

## How a face is made to feel

A feeling is a pattern of pulls by 21 muscles, named for the units of the Facial Action Coding System. The pulls move the points the clay is built on, so skin, brows, lashes, stubble, colour and folds all go together. Teeth are fastened to bone and move only with the jaw. Folds deepen as the muscles that make them pull, and are deeper in an older face.

```java
Pulls p=feeling(HAPPY,100);                    // or SAD, ANGRY, AFRAID, SURPRISED_, DISGUSTED, SCORNFUL, LAUGHING_
p.one_side(1,AU_OUTER,60);                     // and lift the left brow
Pulls half=between(feeling(ANGRY,100),p,50);   // part of the way from one to another
Scene s=sitting(somebody(0),half,9);           // somebody, feeling that, in the studio
```

| File | What it holds |
|---|---|
| `lib/clay` | Lumps melted together or cut away; brush strokes laid on the skin; openings with margins, for lids and lips |
| `lib/bricks` | The clay sampled at half a millimetre where there is a surface, and hardly at all elsewhere |
| `lib/looks` | Shape, life, skin, hair and manner |
| `lib/folk` | Invented people by number, or by asking |
| `lib/ear` | The numbers that make an ear somebody's own |
| `lib/measure` | A head measured from its skin, as a surveyor would |
| `lib/lips` | The mouth: two peaks and a dip above, two pillows below, a fine rim, tucked corners |
| `lib/muscle` | The muscles, the feelings, and where a point of flesh goes |
| `lib/face`, `lib/mouth` | The head; teeth, gums, tongue, eyes, shirt |
| `lib/skin` | Blood, pigment, oil and pores over the face; lips; the white of the eye |
| `lib/tress` | Hairs as light meets them |
| `lib/locks`, `lib/hairs` | The hair of the head, grown in locks that follow a few thousand guides; brows, lashes and beards |
| `lib/light` | Light followed through skin, hair and eye |
| `lib/film` | The lens, the grain cleared, and the picture |
| `lib/sitting`, `lib/view` | The studio and the camera |

No hair goes through a head or a shirt. Each is laid clear of the skin at every step, a last pass takes out any piece that is not, and a test looks along every piece on everybody, some 15 million of them. A parting is grown in mirrored pairs, so the crease lies alike on both sides, and a test measures that too.

Skin keeps its detail because pigment is not smoothed. Grain is cleared from the light alone, and what the pigment takes, which is known without chance, is laid over it afterwards as sharp as it is.

Heads are held to published measures of real ones: how far round, how high the forehead, how far from the eye to the hair at the temple. A test measures everybody and fails if one strays.

From [Keel's medical library](../keel-medical/README.md) it uses, unchanged, the arithmetic, the tissues and their optics, a few helpers for shapes, and the rule on age. It uses nothing from the game.

## Build and draw

After `make native`, from this folder:

```sh
python3 build.py portrait                                 # through the C back end, which is quicker to run
python3 build.py portrait --native                        # with no C at all: the same picture, to the byte
python3 draw.py out.png 9 0 1 100 5 720 796 24 100        # who, from, into, how far, view, width, height, samples, clean
python3 pictures.py                                       # every picture here: some hours on two processors
python3 tests/check.py
```

Feelings are numbered from 0, at rest, in the order of `lib/muscle`. `programs/look` draws bare clay in seconds, for judging shape.

## Rules

Keel's Acceptable Use Policy binds this library (`research/keel-k7/ACCEPTABLE-USE.md`; the project-wide text is #1221). Everybody is grown and clothed. No real person's photograph, scan or likeness may be put here. `tests/check.py` keeps a list of the pictures allowed, and a test checks that no skin shows below the neck of the shirt.

## Known limits

- **Nearer to photographs, not yet mistaken for them.** Eyes and mouths give it away first, and hair at few samples looks brushed on. There is no down on the cheeks and no wet line along the lids.
- **The folds are drawn where anatomy puts them, not grown.** Skin does not slide, bunch or resist, and pores do not stretch with it.
- **The starting points are averages, by eye.** `plain_woman` and `plain_looks` say how faces differ on the average between women and men, not how any one person must look. How age, sun and smoke wear a face is a rule of thumb, fitted to no data.
- **By eye:** how far each muscle carries the flesh, how strong each is in a feeling, proportions other than those measured, where blood and oil lie, and the hair. Nobody trained in the Coding System has checked the feelings, and nobody clinical has checked anything.
- **Dark skin is corrected by eye.** The published pigment figures alone came out too orange, so part of what the pigment takes is taken evenly from all three colours. This is not in the medical library.
- **Two measures do not agree with the survey.** Noses stand out some 6 mm less from the lip, and faces are some 7 mm shorter from the dip of the nose to the chin. Part of that is where each is measured from; part is the sculpture.
- **The survey is of one country's workers.** It has no figures for most of the places named here, and four broad groups for all the rest.
- **Falling hair is thicker than life.** A strand is about 0.1 mm through where real ones average 0.08 ([PMC7035527](https://pmc.ncbi.nlm.nih.gov/articles/PMC7035527/)), so that fewer of them cover a head.
- **The measures come from few peoples.** The hairline figures are from adults in Japan aged 20 to 39, and need not hold elsewhere or later in life.
- **Slow.** A minute or two for a small picture on two processors, longer with long hair.
- **People differ in how they show a feeling, and cultures do too.** These patterns are conventional ones for drawing with. They are not evidence of what anybody feels.

## Sources

- Muscles and feelings: P. Ekman and W. Friesen, *Facial Action Coding System* (1978); with J. Hager (2002).
- Head measures: K. Kashiyama and others (2021), [PMC8367035](https://pmc.ncbi.nlm.nih.gov/articles/PMC8367035/), for heads, hairlines and temples; [doi 10.1007/s00276-016-1771-1](https://doi.org/10.1007/s00276-016-1771-1) for foreheads. Photographs of real people were looked at for how hair falls in general; none is kept here or copied.
- Sizes of face and how they vary: Z. Zhuang and B. Bradtmiller (2005), [survey of 3,997 workers](https://stacks.cdc.gov/view/cdc/190020); Z. Zhuang and others (2010), [differences among groups](https://stacks.cdc.gov/view/cdc/187926).
- Braids, twists, locs, rows, fades and ringlets follow ideas from the Keel hair library (`research/keel-hair`, #1279). The code is this library's own, for its own heads; that one has far more styles, and moves them.
- Methods are credited at the head of each file that uses them.
