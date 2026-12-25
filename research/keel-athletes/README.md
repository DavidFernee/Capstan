# Keel athletes

**Status:** research prototype, stacked on #1248 (furniture), whose light tracer it uses. Not a supported contract. Not medical.

People of different builds, ages and colouring, running, jumping, sitting, kicking, handballing and bouncing a football, shooting and dribbling a basketball, and bowling a cricket ball. All Capstan: the bodies, the clothes, the hair, the grass and the camera. There is no C host, shader, graphics card, imported mesh, scan or photograph.

![Ten athletes](images/ten.jpg)

*Everybody here is invented, and so are their clubs.*

## Use it

```java
Paints p=paints();
Athlete a=athlete(adult_of(Grown.Woman,1690,57,26).trained(720),12);     // 1690 mm, 57 kg, aged 26, fit; face number 12
a.pose=running();a.b.melanin=640;a.cut=PONYTAIL;a.hair=0x1C1614;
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

## How it works

| File | What it has |
|---|---|
| `lib/build`, `lib/rig`, `lib/plays` | What a body is like, where its bones lie in a pose, and the poses |
| `lib/clay` | One continuous surface melted together from bars, with groups that melt only at the joint they share, so a hand on a hip does not weld |
| `lib/flesh` | About 200 muscles, bones and pads of fat, joints crossed where they cross them; fingers that close until they touch what is held |
| `lib/putty`, `lib/visage`, `lib/head` | The face: skull, flesh, lids, lips, ears and folds, moved by muscles and worn by years. `head` draws its measures by number and sets it on the neck |
| `lib/tape` | A tailor's tape, for holding a body against published girths |
| `lib/felt`, `lib/tailor`, `lib/shod` | Clothes cut round the body in a fitting room, then carried on it into the pose by extended position-based dynamics; shoes and socks |
| `lib/tresses`, `lib/person_parts` | Hair by the strand, brows, lashes, beards; the colouring of skin and eyes |
| `lib/camera`, `lib/paints`, `lib/oval` | Paths of light from a sun and sky, light spreading under skin, hair lit along its length, a lawn of real blades, balls and a bench |
| `lib/person`, `lib/scenes` | Everything put together |

## Rules kept

- **Everybody is an adult.** Age is a type that cannot hold less than eighteen; `refused/` shows the compiler saying so.
- **Everybody is dressed.** `enter` is the only way into a picture and it dresses the body first. Skin under clothes is taken away, not hidden.
- **Nobody real.** Faces are drawn by number. There is no way in for a photograph, a scan or marks from one.
- [Keel's Acceptable Use Policy](../keel-k7/ACCEPTABLE-USE.md) applies.

## Checked

`research/keel-athletes/check.sh`, after `make native`:

| What | Result, native compiler |
|---|---|
| Six bodies, 1610 to 1980 mm and 55 to 104 kg | Each takes up the room its weight should, to within 3 percent, allowing for muscle being denser than water, and stands within 3.5 percent of its height (within 1 percent in these six) |
| A man of 1860 mm and 87 kg and a woman of 1690 mm and 62 kg, taped as players are | Twelve girths, each within two standard deviations of a published mean: neck, chest, waist, hip, flexed arm, thigh and calf |
| One body in ten poses | Keeps 98 to 101 percent of its volume and the length of its bones; 8 to 24 open edges in some 87,000 triangles, so the skin is very nearly but not quite closed |
| Shorts and a singlet carried into a drop punt | No point more than 2 mm inside the body; under 2 percent of threads stretched by more than a quarter |
| Programs the compiler must refuse | 2 of 2 |

59 measurements in all. The girths are held to published means; the other limits were chosen here, not taken from a standard. The girths come from different sports (rugby backs, basketball and soccer professionals), because no full table for Australian football was found. The first limit tried for cloth, 5 percent of threads stretched by more than an eighth, was not met: 6 to 10 percent were. It was replaced by the one above and the waistband's elastic was left out of the count.

## Known limits

- **Not yet indistinguishable from photographs.** At the size of a whole figure they can pass at a glance. Close to, hair gives it away first: its shine lies in patches, and loose hair is too thick. Then skin with too little shine, and cloth without seams.
- **Pinholes.** A few black dots a pixel or two across show on the neck of the bearded man in his close-up. The cause is not found.
- **The face and the ponytail are copies.** `lib/tail`, the ponytail equation of Goldstein, Warren and Ball (2012), is Keel's hair library's own file (#1279). `lib/putty` and `lib/visage` were taken from Keel's face library (#1289) and renamed. That library is built on the medical one, which is never built together with the game's files used here. An advance in either has to be carried across by hand.
- **Slow.** On one processor core, through the C back end, with two running at once, a person takes three to four minutes to make and one to six to photograph at 880 by 1100 with 32 samples. That is slower than before the new face and hair. The native compiler's code is slower. Not for live display.
- **Stills.** The clothes are moved into the pose, but there are no films yet, and nothing here is animated from one moment to the next.
- **Shapes and colours are judged by eye**, against ordinary anatomy. Weight, height and girths are what is measured. The muscles are placed for their effect on the skin and no anatomist has checked them.
- Poses are written by hand from general knowledge of each game. No coach or player has looked at them.
- Cloth does not feel itself, and shoes do not crease. Numbers on jumpers are plain block figures.
- `lib/camera` repeats methods of keel-furniture's `darkroom` and #1222's renderer. They should become one library.
- Nothing is proved in HOL, none of this is in CI, and the repository's full suite was not run.

## Sources

- Faces: Keel's face library, #1289, and the sources it names, among them P. Ekman and W. Friesen, *Facial Action Coding System* (1978).
- S. F. F. Gibson, *Constrained elastic surface nets* (1998). M. Macklin, M. Müller and N. Chentanez, *XPBD* (2016). G. M. Chaikin, *An algorithm for high speed curve generation* (1974).
- J. T. Kajiya and T. L. Kay, *Rendering fur with three dimensional textures* (1989). S. R. Marschner and others, *Light scattering from human hair fibers* (2003). H. W. Jensen and others, *A practical model for subsurface light transport* (2001).
- Girths: D. F. Hamilton and D. Gatherer, 27 rugby union professionals ([PMC4130114](https://pmc.ncbi.nlm.nih.gov/articles/PMC4130114)); K. Gryko and others, 35 basketball professionals ([PMC5969204](https://pmc.ncbi.nlm.nih.gov/articles/PMC5969204)); ISAK standards for 184 male and 173 female soccer players ([PMC10975034](https://pmc.ncbi.nlm.nih.gov/articles/PMC10975034)). Heights and weights in the football pictures are near those of McCaskie and others for AFL and AFLW squads ([doi 10.1186/s13102-022-00561-8](https://doi.org/10.1186/s13102-022-00561-8)). Density after W. E. Siri (1961).
- Lengths of limbs as shares of height follow R. Drillis and R. Contini, *Body segment parameters* (1966), rounded.
