# Keel athletes

**Status:** research prototype, stacked on #1280, and that on #1248 (furniture), whose light tracer it uses. Not a supported contract. Not medical.

People of different builds, ages and colouring, running, jumping, sitting, kicking, handballing and bouncing a football, shooting and dribbling a basketball, and bowling a cricket ball. All Capstan: the bodies, the clothes, the hair, the grass and the camera. There is no C host, shader, graphics card, imported mesh, scan or photograph.

![Ten athletes](images/ten.jpg)

*Everybody here is invented, and so are their clubs. This picture is from #1280, before bodies were fitted to people; it has not been drawn again.*

![Sixteen people of different builds, to one scale](images/builds.jpg)

*Drawn with this version, all to one scale. Women: distance runner, lifter, middling, stocky, pear, soft, very heavy, lanky. Men: slight, bodybuilder, swimmer, fit, apple, heavy, wrestler, lanky.*

## Use it

```java
Paints p=paints();
Athlete a=athlete(adult_of(Grown.Woman,1690,57,26).trained(720),12);     // 1690 mm, 57 kg, aged 26, fit; face number 12
a.pose=running();a.b=a.b.coloured(640);a.cut=PONYTAIL;a.hair=0x1C1614;
a.top=kit_(p,1,0xE9573F,0xF4F0E8,0x20242C,0,1);a.bottoms=kit_(p,6,0x20242C,0xE9573F,0xF4F0E8,0,0);
Camera_ c=view_(p,mm3(0,870,60),-48,9000,900,185,6);                     // where it looks, from where, and with what lens
a.enter(c);grassed(c);Pixmap picture=c.take(880,1100,48);
```

`programs/play WHICH SAMPLES WIDE` takes the ten pictures above (0 to 9), and with 10 added, the same moment close to the face. 20 to 35 are the sixteen builds.

| To choose | Write |
|---|---|
| A body | `adult_of(Grown.Man,tall_mm,kg,age).trained(0 to 1000)`, `build_of(Grown.Woman,LIFTER,tall_mm,age)`, `somebody(Grown.Man,417)`, or `asked(...)` as below |
| A moment | `running` `jogging` `marking` `sitting` `kicking` `handballing` `bouncing` `shooting` `dribbling` `bowling`, or a `Stance` of your own |
| Hair | `CROP` `SHORT` `PONYTAIL` `BUN` `CURLS` `BOB` `SHAVED`; `beard`, `shadow`, `grey` |
| Clothes | `sleeve`, `hem`, `neck`, `leg`, `loose`, `ease` in millimetres; `kit_` for the pattern, colours and number |

A `Stance` is written as one would describe it: how pelvis, chest and head are turned, and which way each limb points. Lengths do not come into it, so one stance fits every body.

## How it works

| File | What it has |
|---|---|
| `lib/measured`, `lib/build`, `lib/frames` | How long and round people are, the sealed body and its limits, and sixteen named builds |
| `lib/sections`, `lib/fitting` | The trunk and limbs as tubes through measured sections, and the thicknesses that make them tape as people do |
| `lib/plainly` | A body in a close suit, seen squarely, for looking at its shape |
| `lib/rig`, `lib/plays` | What a pose is, where its bones lie in a pose, and the poses |
| `lib/clay` | One continuous surface melted together from bars, with groups that melt only at the joint they share, so a hand on a hip does not weld |
| `lib/flesh` | Muscles laid just under the skin of the tubes, which lift it the more the leaner and stronger somebody is; joints crossed where they cross them; fingers that close until they touch what is held |
| `lib/putty`, `lib/visage`, `lib/head` | The face: skull, flesh, lids, lips, ears and folds, moved by muscles and worn by years. `head` draws its measures by number and sets it on the neck |
| `lib/tape` | A tailor's tape, for holding a body against published girths |
| `lib/felt`, `lib/tailor`, `lib/shod` | Clothes cut round the body in a fitting room, then carried on it into the pose by extended position-based dynamics; shoes and socks |
| `lib/tresses`, `lib/person_parts` | Hair by the strand, brows, lashes, beards; the colouring of skin and eyes |
| `lib/camera`, `lib/paints`, `lib/oval` | Paths of light from a sun and sky, light spreading under skin, hair lit along its length, a lawn of real blades, balls and a bench |
| `lib/person`, `lib/scenes` | Everything put together |

## Any body that people have, and no other

![The same eight requests before and after](images/before-after.jpg)

*Above, #1331. Below, this version. The same height, weight, age and training was asked for in each column; only the arms hang differently. The suit is part of the drawing.*

```java
Asked q=asked(Grown.Woman,1720,74,31).fat(260).more(SHOULDERS,150).more(LEGS,-80);      // 26.0 percent fat; shoulders 1.5 spreads broad, legs 0.8 short
match(q.made()){case Made(b){...}case Refused(why){println(why);}}
```

**Where the shapes come from.** The US Army measured 4,082 men and 1,986 women in 2012 (ANSUR II) and published every one. The 6,066 aged eighteen or more are used here. From height, lean mass, fat and age, `lib/measured` gives the length of each bone and the girth, breadth and depth of each part, with the scatter left over. A body is taped by the library itself and altered until it agrees.

**Seventeen proportions** can differ between two people of one height and weight: nine lengths and eight girths, each asked for in hundredths of its spread. They are not free of one another, because long thighs go with long shins. What is limited is how odd they are together (Mahalanobis distance). The limit, 62, is that of the oddest of the 6,066.

**What nobody is.** `Physique` is sealed: its numbers can be read and not written, and only `lib/build` makes one, after these have been met.

| Limit | Men | Women | From |
|---|---|---|---|
| Height, mm | 1400 to 2310 | 1400 to 2180 | Upper: the tallest professional basketball players. **Lower: chosen here** |
| Weight for height, kg/m² | 16 to 60 | 16 to 60 | **Chosen here.** Below 16 is severe starvation, which this library is not for; people do weigh more than 60, but the shapes were not tried there |
| Fat, percent of weight | 4 to 55 | 10 to 62 | **Chosen here**, near the edges of the 6,066 and of sport |
| Lean mass | up to 700 g for each cm of height | up to 500 | Men: Kondo and others (1994). **Women: chosen here** |
| Lean mass for height squared | 13.5 to 35.5 kg/m², the top less for the lean | 12 to 28 | The heaviest wrestler Kondo measured is just inside. **The rest chosen here** |
| Proportions together | no odder than the oddest measured | the same | ANSUR II |

`adult_of` and `trained` cannot refuse, so they take the nearest body there can be. A face is held to the ordinary spread of each measure in the same way. Bones moved apart by hand are not clothed in flesh.

**What this does not stop.** `lib/clay` is a general tool, and somebody can model any shape with it directly. The promise is about bodies made as bodies.

### How near the weight comes by itself

Girths alone do not say what is between them. After the tapes agree and before anything is done about weight, the eighteen bodies in `programs/limits` took up from 8.9 percent less room to 1.7 percent more than their weight needs, women nearly always less. The sections nobody taped are then let out or taken in, by an eighth at most.

## The neck

![Three heads and necks, before above and after below](images/necks.jpg)

- **It curves.** Six joints run from below the seventh vertebra to the skull. Of a turn, six tenths is made above the second vertebra, as in people; the split of a bend is a round figure.
- **It stops.** A head asked to go further than 58 degrees down, 59 back, 42 to a side or 71 round goes that far and no further.
- **Its muscles hold on to bones.** Sternomastoid runs from behind the ear to breastbone and collarbone, splenius from the skull to between the blades, and trapezius from the neck to the point of the shoulder. The first two thicken as they shorten. The shoulders stay where they are when the head moves.
- **The head stands forward,** over the front of the shoulders and not behind them.

`programs/turns 0` (a man), `1` (a woman) or `2` (a heavy man) draws a plain clay head and neck in six positions from four sides, to be looked at after any change.

## Rules kept

- **Everybody has a body that people have.** See above; `refused/` shows the compiler stopping four ways round it.
- **Everybody is an adult.** Age is a type that cannot hold less than eighteen; `refused/` shows the compiler saying so.
- **Everybody is dressed.** `enter` is the only way into a picture and it dresses the body first. Skin under clothes is taken away, not hidden.
- **Nobody real.** Faces are drawn by number. There is no way in for a photograph, a scan or marks from one.
- [Keel's Acceptable Use Policy](../keel-k7/ACCEPTABLE-USE.md) applies.

## Checked

`research/keel-athletes/check.sh`, after `make native`. It runs `programs/checks`, `programs/limits` and `refused/`:

| What | Result, native compiler |
|---|---|
| Six bodies, 1610 to 1980 mm and 55 to 104 kg | Each takes up the room its weight should, to within 3 percent, allowing for muscle being denser than water, and stands within 3.5 percent of its height (within 1 percent in these six) |
| A man of 1860 mm and 87 kg and a woman of 1690 mm and 62 kg, taped as players are | Thirteen girths, each within two standard deviations of a published mean: neck, chest, waist, hip, flexed arm, thigh and calf |
| A man's and a woman's neck, the head level and in six positions | From the root of the neck to the ear is 58 and 60 degrees up (published 50.0, spread 5.2), on the upright side. The shoulders move by less than 2 mm, the neck keeps its girth to within 8 percent, and head, neck and shoulders stay one piece |
| Heads asked to go too far | Stop within a degree of the published range |
| One body in ten poses | Keeps 98 to 101 percent of its volume and the length of its bones; 8 to 24 open edges in some 87,000 triangles, so the skin is very nearly but not quite closed |
| Shorts and a singlet carried into a drop punt | No point more than 2 mm inside the body; under 2 percent of threads stretched by more than a quarter |
| Sixteen bodies nobody has, asked for by name | All refused, each for the right reason |
| Sixteen builds, both sexes, 1400 to 2180 mm, three ages | 1,344 of 1,344 are people |
| 4,000 bodies asked for at random, most of them impossible | None made outside the limits |
| 1,000 women drawn by chance | None odder than the oddest measured; they average 1630 mm (survey 1629), and legs go with knees by 0.615 (survey 0.655) |
| Eighteen people from 1400 to 2310 mm and 42 to 163 kg | Eleven girths each within half a percent of the survey's figure for that body; room within 3 percent of what the weight needs, 4 for the thinnest and heaviest |
| Programs the compiler must refuse | 6 of 6 |

184 measurements in all. The survey's girths are what bodies are fitted to, so agreeing with them shows that the fitting works, not that it is right. The thirteen sportspeople's girths above come from other studies and are not fitted to: they are the independent check. Those girths are held to published means; the other limits were chosen here, not taken from a standard. The girths come from different sports (rugby backs, basketball and soccer professionals), because no full table for Australian football was found. The first limit tried for cloth, 5 percent of threads stretched by more than an eighth, was not met: 6 to 10 percent were. It was replaced by the one above and the waistband's elastic was left out of the count.

## Known limits

- **Not yet indistinguishable from photographs.** At the size of a whole figure they can pass at a glance. Close to, hair gives it away first: its shine lies in patches, and loose hair is too thick. Then skin with too little shine, and cloth without seams.
- **The face and the ponytail are copies.** `lib/tail`, the ponytail equation of Goldstein, Warren and Ball (2012), is Keel's hair library's own file (#1279). `lib/putty` and `lib/visage` were taken from Keel's face library (#1289) and renamed; `putty` has since had a fault in its distances put right here (a thin plate, such as an ear, seemed far too near along its own plane). That library is built on the medical one, which is never built together with the game's files used here. An advance in either has to be carried across by hand.
- **Two sorts of people are missing.** Those under 1400 mm, among them most people with dwarfism, whose proportions the survey does not hold; and those over 60 kg/m².
- **The survey is of American soldiers,** 1.41 to 1.99 m, 36 to 144 kg and 18 to 58 years. Beyond that its rules are carried on, and nobody has checked them there. Their fat was not measured: it is worked out from a tape by the US Navy's formula, and a woman's then lowered by 4.5, a figure chosen here because her waist was taped at a different place.
- **Shoulders of the very heavy and very thin** can miss the survey's breadth by several centimetres, and lines show at the crotch and the back of the elbow.
- **Neck muscles** are placed by height; a neck long or short for its height is not carried through them. #1341, which moves the head by them, is not merged in here yet.
- **Slow.** On one processor core, through the C back end, with two running at once, a person takes three to four minutes to make and one to six to photograph at 880 by 1100 with 32 samples. That is slower than before the new face and hair. The native compiler's code is slower. Not for live display.
- **Stills.** The clothes are moved into the pose, but there are no films yet, and nothing here is animated from one moment to the next.
- **Shapes and colours are judged by eye**, against ordinary anatomy. Weight, height and girths are what is measured. The muscles are placed for their effect on the skin and no anatomist has checked them.
- Poses are written by hand from general knowledge of each game. No coach or player has looked at them.
- Cloth does not feel itself, and shoes do not crease. Numbers on jumpers are plain block figures.
- `lib/camera` repeats methods of keel-furniture's `darkroom` and #1222's renderer. They should become one library.
- Nothing is proved in HOL, none of this is in CI, and the repository's full suite was not run.

## Sources

- Bodies: C. C. Gordon and others, *2012 Anthropometric Survey of U.S. Army Personnel* (Natick TR-15/007), and its [public files](https://ph.health.mil/topics/workplacehealth/ergo/Pages/Anthropometric-Database.aspx). Three copies on GitHub were compared; the two complete ones for men and all three for women are the same to the byte. `sources/measured.py` works out the tables again and is not needed to build or run anything. Fat from a tape: J. A. Hodgdon and M. B. Beckett (1984). Most lean mass: M. Kondo and others, *Upper limit of fat-free mass in humans* ([doi 10.1002/ajhb.1310060509](https://doi.org/10.1002/ajhb.1310060509)).
- Faces: Keel's face library, #1289, and the sources it names, among them P. Ekman and W. Friesen, *Facial Action Coding System* (1978).
- S. F. F. Gibson, *Constrained elastic surface nets* (1998). M. Macklin, M. Müller and N. Chentanez, *XPBD* (2016). G. M. Chaikin, *An algorithm for high speed curve generation* (1974).
- J. T. Kajiya and T. L. Kay, *Rendering fur with three dimensional textures* (1989). S. R. Marschner and others, *Light scattering from human hair fibers* (2003). H. W. Jensen and others, *A practical model for subsurface light transport* (2001).
- Girths: D. F. Hamilton and D. Gatherer, 27 rugby union professionals ([PMC4130114](https://pmc.ncbi.nlm.nih.gov/articles/PMC4130114)); K. Gryko and others, 35 basketball professionals ([PMC5969204](https://pmc.ncbi.nlm.nih.gov/articles/PMC5969204)); ISAK standards for 184 male and 173 female soccer players ([PMC10975034](https://pmc.ncbi.nlm.nih.gov/articles/PMC10975034)). Heights and weights in the football pictures are near those of McCaskie and others for AFL and AFLW squads ([doi 10.1186/s13102-022-00561-8](https://doi.org/10.1186/s13102-022-00561-8)). Density after W. E. Siri (1961).
- Necks: girth of 8 women who play university football ([PMC5349392](https://pmc.ncbi.nlm.nih.gov/articles/PMC5349392)); the angle from neck to ear, 98 young adults standing ([PMC11042887](https://pmc.ncbi.nlm.nih.gov/articles/PMC11042887)); the upper neck's share of a turn ([PMC6467451](https://pmc.ncbi.nlm.nih.gov/articles/PMC6467451)); how far a neck goes, Celik and others (2023), as given in Keel's medical library (#1223), not read again here.
- Lengths of limbs as shares of height follow R. Drillis and R. Contini, *Body segment parameters* (1966), rounded.
