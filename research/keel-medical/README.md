# Keel medical library

**Status:** first stage of a research prototype. **Not medical.** Nobody clinical has reviewed it. Do not use it, or describe it as fit, for diagnosis, treatment, dosing, device design or teaching anatomy.

Human models drawn by the physics of light in tissue, and in time digital twins of the body's systems. All of it is Capstan. No library, imported mesh, shader or C renderer is used.

![An invented man's head, drawn by this library](head.jpg)

*Nobody in particular: the head is made from average measurements.*

![The same man at rest, in thin air, after losing blood, and with jaundice](blood.jpg)

*The same man four times: at rest, breathing air at 330 mmHg, after losing 1.1 litres of blood, and with 250 micromoles of bilirubin a litre. Only the blood differs. The first three come from the circulation twin; the bilirubin is set by hand. The colours have not been compared with patients.*

## Apart from the game

The medical library uses nothing from `research/keel-k7`, and the game's build uses nothing from here. An advance made here may be offered to the game as a change of its own. `tests/check.py` fails if either build names the other's files.

## Rules

Keel's Acceptable Use Policy binds this library too (`research/keel-k7/ACCEPTABLE-USE.md`; the project-wide text is #1221).

1. **Everybody is an adult.** An age under eighteen cannot be written down.
2. **Everybody is clothed.** Below the neck there is a shirt, and a test fails if skin shows through it.
3. **No real person's photographs, scans, measurements or likeness** may be put in this repository, whoever consents.

## What there is

| Folder | What it holds |
|---|---|
| `lib/core` | Whole-number arithmetic, the same to the last bit everywhere; repeatable noise |
| `lib/tissue` | `optics`: how blood, melanin, bilirubin and scattering colour a tissue. `kinds`: thirty tissues by name |
| `lib/form` | `atlas`: a body's parts by name, side and system. `solid`: anatomy sculpted from lumps that melt together or cut. `scan`: many solids sampled on a grid. `strand`: single hairs |
| `lib/light` | `trace`: paths of light that glance off, or go in, scatter, are absorbed and come out elsewhere |
| `lib/human` | `adult`, `head` (from nine measurements and eight features, such as how low and thick the brows are), `hair` (brows, lashes, cropped hair), `likeness` (those measurements worked out from points marked on two or more photographs) |
| `lib/skeleton` | `bones`: 179 bones, with 48 cartilages, discs and menisci, each a solid with its own name and side, for any height. `joints`: how far forty-three movements go, by sex and age. `arm`: the shoulder blade and collarbone that go with a lifted arm, and the turning forearm. `jaw`: a jaw that opens, and the muscles of the face by what they are fixed to |
| `lib/heart` | `heart`: ventricles, receiving chambers, great vessels, coronary arteries in their fat; whole or opened, at the size the twin's blood makes it |
| `lib/twin` | `body`: the systems joined, speaking to one another once a second. `breathing`: air, the gases it carries and the drive to breathe. `kidneys`: water and salt, urine, and fluid moving between blood and tissues. `sugar`: glucose and insulin (Bergman's minimal model). `warmth`: a core and a skin, with blood flow, sweat and shivering (after Gagge's two-node model). `circulation`: heart and blood vessels as a closed loop, with the quick reflex that holds the pressure up, and the oxygen the blood carries. `evidence`: what was measured and what was simulated, as different types |
| `lib/organs` | `muscles`: 60 named muscles from the jaw to the foot, and the thin sheets of the face, which pull on skin rather than bone. `senses`: eye and its nerve, ear from the lobe to the spiral within, nose, tongue, salivary glands. `lymph`: thymus, tonsils, the great duct and the groups of nodes a clinician feels for. `chest`: airways, lungs, diaphragm, gullet, and the heart set in its place. `belly`: liver, bile, stomach, pancreas, spleen, bowel, kidneys, bladder, glands. `nerves`: brain, cerebellum, brainstem, cord, the limbs' nerves |
| `lib/person` | **the front door**: a whole person, their twins, their parts by name, and a picture of any of them |
| `lib/skin` | `record`: numbered spots at known sites, with dated sizes, and whether each is as it was. `body_map`: a plain figure, with no face and no likeness, carrying those spots where they lie. `patch`: a close view of one patch of skin with a spot on it |

No colour of skin is painted. The colour follows from the blood and pigment in it, so a twin whose blood loses oxygen turns blue without anybody choosing that.

## Skeleton and heart

![A skeleton, and its skull, chest, hip and hand closer to](skeleton.jpg)

![A heart full, emptied, and opened from the front](heart.jpg)

*The heart fullest and emptiest in one beat of the circulation twin at rest, then opened. Its blood is the twin's; its colours come from its tissues.*

The bones and the heart are sculpted by eye from general knowledge of anatomy, to usual proportions. **No anatomist has checked them, and they are not for teaching or measuring from.** The skull is made as two bones, and the six of the ears and the hyoid are left out, which is why there are 179 bones and not 206. All bones scale alike with height, which real ones do not. The heart has no valves, papillary muscles or conducting tissue yet, and its receiving chambers do not beat.

## A likeness from photographs

`likeness(photos, agreement, age, pupils)` in `lib/human/likeness.cap` takes points marked on photographs, works out each camera and the head together, and answers `Done`, or says why not. It does not find faces in pictures or recognise anybody: the points are marked by hand. Whoever asks must say whose agreement there is, which nothing here can check. A number the photographs do not settle stays at the average, and `settled()` says so. Size comes from the distance between the pupils; without it the photographs give proportions only.

`programs/fit.cap` runs it, and keeps back each photograph in turn to see how well the others foretell it. Tried on six photographs of one consenting adult, kept out of this repository, the marks in the photograph kept back were missed by 3.3 mm, middling, against 4.3 mm for the average head. That is one person, with marks placed by eye. It settles proportions, not looks: the features, the hair and the skin are still set by hand.

## The front door

`lib/person.cap` is the one file most work needs. Everything else can be ignored until it is wanted.

```java
Patient p = grown_man(1750);          // or grown_woman(1620), or patient(tall, looks)
p.live(3600);                         // an hour of breathing, beating, filtering and warming
List<Simulated> row = p.monitor();    // pulse, pressures, oxygen, breaths, warmth, sugar
if (let e = p.part_named("liver")) { ... }      // any part, by name
List<string> gut = p.names_of(System.Digestive);
if (let s = p.show("left kidney", 8192, 6000)) { ... }   // a stage and a camera, ready to draw
```

`show()` takes the name of a part, the name of a system (`skeleton`, `breathing`, `digestion`, `nerves`, `water`, `glands`, `circulation`, `lymph`), or `everything`, and works out the grid and the camera itself. `show_asked()` is the same for a name that came from outside: it is matched against the body's own names, so text from outside never reaches anything else.

## Organs

![The airways and lungs, the gut, and the brain and nerves](organs.jpg)

![The muscles, the lymph, the ear's spiral, an eye, and the skeleton](systems.jpg)

357 named parts in all: 179 bones with their cartilages; the airways branching five times into five lung lobes, with the diaphragm and gullet; the liver, gallbladder and bile duct, stomach, pancreas, spleen, small and large bowel and appendix; the kidneys, their tubes, the bladder and the adrenal glands; the thyroid; the brain, cerebellum, brainstem, cord and the great nerves of the limbs; 60 muscles; the eye, ear, nose and tongue; and the thymus, tonsils, lymph duct and node groups. The heart is carried into the chest from `lib/heart`, so the same heart beats there as stands alone.

**Sculpted by eye from general anatomical knowledge and checked by nobody.** The deep muscles, the hand's and foot's own and the small ones of the back are not there, so 60 stands for over 600. The reproductive organs are not here: how they are to be shown is the maintainer's decision.

## Build and check

After `make native`, from the repository root:

```sh
python3 research/keel-medical/tests/check.py
research/keel-medical/build/portrait head 480 528 72 0 1 > head.rgb         # raw bytes, red green blue
research/keel-medical/build/anatomy names                                   # every name this body answers to
research/keel-medical/build/anatomy 'left kidney' 30 10 300 300 24 0 1 > kidney.rgb
```

The first word is one of `head`, `front`, `side`, `thin-air`, `bled` or `jaundiced`. `programs/anatomy.cap` takes any name the body answers to, then degrees round and above it; `heart-opened` and `heart-emptied` show the heart alone.

The last two numbers are a band and how many bands, so that a picture can be shared among processors.

## Checked

- A hundred and forty tests in Capstan (`tests/library.cap`): arithmetic, absorption and scattering against the published figures, shapes, hairs, the age rule, the shirt covering everything below its neck, the skin record, the circulation, finding a made-up head again from marks, the skeleton's bones and symmetry, the joints' ranges, the body map's placing of every site on both sides, the mark that never shrinks out of sight, the width and pigment of a patch, and the heart's volumes and arteries, and the whole body at rest, holding its breath, in thin air, after a meal, after losing blood, after drinking, in heat, cold and work; and that every part has its own name and lies where it belongs.
- At rest the body settles at 93 mmHg of oxygen and 39 of carbon dioxide, 13 breaths a minute of 480 ml, glucose at 5.0 mmol/l, a core of 36.8 °C and a skin of 31.9 °C; 75 g of sugar peaks at 9.3 mmol/l after half an hour and is back under 5 by two hours; at 500 W of work the core reaches 37.5 °C with the skin at 36.5 and 260 g of sweat an hour. The circulation settles at 111/74 mmHg, 68 beats and 5.3 litres a minute, inside the ordinary ranges the test sets. After losing 900 ml it settles at 86/71 and 109 beats. Its strengths were chosen to give a normal rest, so that is not evidence that it is right about anything else.
- Blood is neither made nor lost, to the last bit.
- The C-free native build and the C build draw the same picture to the byte.
- The compiler refuses an age made without the constructor.

## The face

The first face had a heavy bar of bone across the brows, a forehead that sloped back from it, and the eyes set deep
behind — the proportions of an older kind of human than the one meant. The eye now sits six millimetres further forward,
its front nearly level with the brow; the brow is two arched ridges with a hollow between them rather than one bar; and
the forehead stands up instead of sloping. The face carries the fine relief worked out for the close view of a patch of
skin, which is what the medical work gives back to the portrait.

![the muscles of the face on the skull](face.jpg)

![at rest, smiling, speaking, wincing, surprised](faces.jpg)

What those muscles do to the skin is in `lib/human/expression.cap`. The muscles, their order, their names and their
scale are not this library's own: they are Keel's, from `research/keel-k7/lib/people/expression.cap`, where the thirteen
pulls already carry their Facial Action Coding System numbers, their moods, their timing and what work and the sun do to
a face. A face set there can be drawn here without translation, and what is added here is only what each pull does to
the skin of a measured head.

The two sessions had each begun a face. Keel's is the better vocabulary — thirteen pulls, two of them a side, a smile
that goes either way into a frown because it is the same muscle — and this library now uses it rather than a seventh
of it under other names. `head_moved(measurements, features, expression)` draws the face; what a face is doing is part
of its `Looks`; and `portrait smiling|speaking|wincing|surprised` are four faces made of those thirteen numbers. An
open jaw cuts a hole between the lips rather than drawing a longer line.

Nothing here is a feeling. A smile is the corner of the mouth drawn up and out, which is what that muscle does, and
whether a face means it is not a thing this library knows: Keel's `people/feeling.cap` is where that question is asked.

The muscles of the face are in the atlas with the rest of the muscular system: frontalis, the two rings of the eyes and
the mouth, corrugator, procerus, nasalis, the levator of the upper lip, both zygomatics, risorius, buccinator, the
depressors of the mouth corner and lower lip, mentalis, platysma and occipitalis, beside the temporalis and masseter
that were already there. Each now runs between two named places, as the next section says, and no deeper layer of the face is modelled. `anatomy head` and
`anatomy "head and neck"` draw them: those two ask for a region rather than a system, by where each part's middle lies,
since the face's muscles, bones, nerves and glands belong to four systems but to one face.

### A jaw that opens

`lib/skeleton/jaw.cap` opens the mouth. A jaw is not a hinge: it turns about its two condyles while the condyles slide
forward and down. Ferrario and others (2005) measured 34 degrees of turn in men and 32 in women, and found the turn to
be 77 per cent of the movement, so the slide here is the other 23. What the lower front teeth then travel is worked out
from the bones and not set: 55 mm, against 56 measured. The slope of the slide was set by eye.

The face's muscles run from bone to skin, and there is no skin in the atlas to fix them to, so the places they pull on
are named: the brow, the lips, the corner of the mouth, the chin. Each is told how much of the jaw's movement it takes.
Thirty-four strands are declared this way. Their leverage on the jaw comes out as it is known to be: the masseter and the
temporalis close it and the platysma opens it. `anatomy skeleton TURN LEAN W H S B BANDS mouth N` shows it open by N
tenths of a degree. The muscles that move the eye are still shapes that ride the skull.

### What the brows were not doing

The thirteen pulls had tests, and they tested the bookkeeping: that `smiling()` sets the smile muscles above a
threshold, that a pull is held between -1024 and 1024, that asking for a muscle that is not there gives nothing rather
than a crash. Nothing asked whether the face actually changed, and one of them did not. Walking in from in front of the
face at each height, raising the brows as far as they go moved nothing at all over the middle two thirds of the face:
it showed only at the outer ends, towards the temples.

Frontalis does not lift a bony ridge. It lifts the skin of the forehead, and that is what reads as surprise or worry
from the front. The lift now carries the forehead with the ridges, fading off upwards so the hairline barely moves. The
test that had said *and nothing else moves with it*, asserting exactly four lumps rise, was asserting the limitation
rather than the anatomy — the same mistake as the elbow's known limit a few commits earlier. It now asserts five, and a
second test walks in from in front at thirteen heights across five widths and requires the face to have moved at almost
all of them, which is the thing that was actually wrong and which no count of lumps would have caught.

Then the same question of all thirteen, from in front and from the side, since a muscle may bulge either way. Two more
looked dead and only one was. The masseter stands out sideways and shows almost nothing from the front, so a clench
read as 0.8 mm of movement until the probe was asked to walk in from the side, where it is 3.6 mm and squares the jaw
in the picture; that was the measurement, not the face. The grief muscles were the real thing: they lift the inner end
of the brow ridge by 4.6 mm and moved the skin by 0.4, the same burial the brows had, and the forehead now carries them
too. The brow stays oblique, because the lift reaches the inner end of the ridge, a third of the middle and none of the
outer end; what it still cannot do is drop the outer end, as a real grieving brow does.

There is now a test that every one of the thirteen moves the face by at least 0.8 mm somewhere, from the front or the
side. Backing the grief change out makes it fail, which is the point of it: it is the test that would have caught both
of these rather than a record of having fixed them.

The resting face is untouched through all of it: at rest every lift is zero, and the committed pictures still match to
the byte.

## Noise

The grain in a picture is Monte-Carlo noise from the walk light takes inside the skin, and nothing else: with the
surface relief turned off it is unchanged, and with every lamp sampled at every bounce rather than one at random it is
unchanged. It falls as the square root of the samples — 7.2 at 48 samples a point, 3.7 at 200 — so a picture meant to be
looked at closely wants a few hundred. A denoiser would be the way to make a quick picture clean, and there is none.

## A body that bends

`turned_about()` turns a built solid about a place: every lump with it, its own axes too, so a bent knee carries the
shin's bones, muscles and skin round rather than sliding them. The sines and cosines are whole numbers of 65536ths, so
a turn is not exact: turned and turned back, the surface is within a fifth of a millimetre of where it was, and that is
what the test asserts.

`skeleton/pose.cap` bends the hip, knee, ankle, shoulder and elbow, in the plane a person walks in. Every angle is
clamped to what that joint usually does at that age and sex, from `skeleton/joints.cap`, before anything moves: a knee
asked for two hundred degrees bends as far as a knee bends and no further, and a movement nobody of that age has is
refused altogether. Joints are taken from the far end inwards, so a thigh carries a bent knee with it. `anatomy skeleton
30 6 W H SAMPLES BAND BANDS seated` draws it.

The joint a limb turns about is now found from the bones, not from a table. A hinge — the knee, the elbow, the ankle —
turns about the centre of the condyles at the lower end of the bone above it, which `end_box()` in `form/solid.cap`
measures: the lowest point of that end, raised by half the end's depth front to back. That is not the line where the
two bones meet; it stands above it by the radius of the condyles, and turning the limb about the joint line itself
would swing it about a point too low. A ball — the hip, the shoulder — turns about the centre of the head of the bone
below it. Only the left bone is read: the right is its mirror in z, and a turn in the walking plane does not use z.

The heights of Drillis and Contini (1966) are kept as the fallback for a frame built without those bones in it, and
they were what the library used before. The difference is measured by holding on to the one lump of the lower bone that
touched the upper bone at rest and asking how far from it the bend takes it — minimising over every pair afresh would
quietly pick a new pair as the limb swings and hide the drift:

| at a knee bent 90° | 1450 mm | 1725 mm | 2000 mm |
|---|---|---|---|
| a fraction of stature | 74 mm | 15 mm | −19 mm |
| from the bone | **6 mm** | **5 mm** | **2 mm** |

At 1750 mm the table was nearly right, which is why this did not show until the limbs stopped scaling with the body.
Once each segment follows its own bone, the knee is no longer at a fixed fraction of stature, and a joint centre that
assumes it is goes wrong fastest in the shortest and tallest bodies — the same place the stature equations are hardest
to satisfy. The two changes needed each other. The elbow was already within 5 mm at every height and is unchanged
within the measurement.

### The elbow was bending the wrong way

Measuring the elbow the same way showed the ulna being driven up to 15 mm into the humerus at 60 degrees, and I wrote
that down as the ulna's shape: that its upper end was a solid piece rather than a notch wrapping the trochlea, so there
was nowhere for it to go. That was wrong twice over. There is a notch, cut in `skeleton/bones.cap` where the humerus's
condyle bar sits. And the part being driven in was not the notch but the olecranon, closing on the back of the humeral
shaft from 20 mm to 5 as the joint bent — the opposite of what an elbow does, since flexion lifts the olecranon out of
its fossa rather than into it.

The forearm was going backwards. At 90 degrees the wrist ended up 249 mm behind the body, on the far side from the
breastbone. `side_turn()` had the elbow turning the same way as the knee, and the comment above it said so in as many
words: *a knee and an elbow bend backwards*. A knee does. An elbow does not — the forearm comes forward and up towards
the shoulder. One sign, and the comment that had licensed it.

The right way round, the contact point holds 6 mm off where it rested at every angle from 20 to 140 degrees instead of
−15, and that 6 mm is the contact sliding round the trochlea rather than anything parting. The bones were right all
along; the direction was not, and a limit recorded against the wrong cause hid it for a while. Nothing had tested which way a joint goes, which is how the sign survived, so the
test now covers all five rather than the two that happened to be in question: the hip and the shoulder carry their
limbs forward, the knee carries the shin back, the elbow carries the forearm forward, the ankle lifts the toes, and
every one of them raises what it carries. Front is read off the breastbone's own position in the built body, so no
change of sign convention can satisfy the test instead of the anatomy.

## Bodies, and why there is no sex in this library

A sex would be one number standing for several facts that vary on their own: which gonads a body has, which inner ducts,
how it is built, and which published reference ranges its blood, lungs and kidneys should be read against. Those come
apart in intersex bodies, and in anyone after a hysterectomy or an orchiectomy, and in anyone on hormones for long
enough. So `lib/human/plan.cap` holds a **plan** — what is there, and which ranges to read it against — and the two
usual bodies are two settings of it among others.

![three bodies built to three plans](bodies.jpg)

`person_of(height, weight, plan, looks)` is the front door. What the plan decides:

| | the plan says | what follows |
|---|---|---|
| Organs | gonads, uterus, tubes, prostate, seminal vesicles | `holds()` decides which parts the atlas builds at all |
| Build | `frame`, 0 to 1000 | the pelvis widens and the shoulder girdle narrows, each limb carried out with the joint it hangs from |
| Chest | `chest`, 0 to 1000 | breast tissue in the atlas, and the shape of the figure a skin map is drawn on |
| Ranges | female or male | blood 65 or 75 ml a kilogram, haemoglobin 135 or 150 g/l, the air left in the lungs after a quiet breath out, what the kidneys filter, the water between the cells, the heat made at rest, and which joint ranges `skeleton/pose` clamps to |

`anatomy man|woman|third ...` draws them. The third is one intersex body given as an example, so that the model can be
seen to need no special case for it: complete androgen insensitivity, which is 46,XY with testes that have not
descended, no uterus, tubes or prostate, a female-typical build, and female reference ranges for most of what these
twins work out. It is one condition among many and stands for none of the others. It was written from the general
clinical picture and checked by nobody.

The outside of the body is not modelled, for any plan. That was left for David to decide rather than settled here.

The arch below the pubic bones is the surest difference between one pelvis and another, and it is the one thing here
that is measured rather than eyeballed. The test finds it in the bone the library actually builds: at each height below
where the two bones meet it looks across the whole depth of the arch for the bone's inner edge, anchors on the apex, and
reads thirty millimetres down. It comes out at 70 degrees for one build and 97 for the other, inside the published bands
of about 50 to 82 and 80 to 100. Reading further down the branch would flatten an angle that is defined at the apex, and
the first version of that test did exactly that and passed anyway, which is why the method is written out here.

What is still weak: the pelvic inlet is only wider and a little flatter, not the different shape it should be; the set
of the hips, the sciatic notch and the sacral promontory are untouched; and the skull is the same whatever the plan,
though a skull is one of the things an anatomist reads a body from.

## The long bones, against published equations

`lib/skeleton/stature.cap` holds the stature regression equations of M. Trotter and G. C. Gleser, *Estimation of stature
from long bones of American Whites and Negroes*, American Journal of Physical Anthropology 10 (1952) 463-514, table 13,
for the American White samples. `stature_from(bone, length, ranges)` is what a forensic anthropologist does with a bone,
and it is also how this library's skeleton is checked: measure the bone it builds, read the stature back, and see how
far that is from the stature the body was built at. Nothing in the skeleton is fitted to these numbers.

At 1750 mm, by the greatest length of the left bone:

| bone | built | reads back | out by | error of the equation |
|---|---|---|---|---|
| femur | 468 mm | 1729 mm | −20 | ±32 |
| tibia | 421 mm | 1847 mm | **+97** | ±33 |
| fibula | 386 mm | 1753 mm | +3 | ±32 |
| humerus | 343 mm | 1762 mm | +12 | ±30 |
| radius | 244 mm | 1712 mm | −37 | ±33 |
| ulna | 270 mm | 1741 mm | −8 | ±33 |

Four of the six are inside one standard error. Two are not, and both are worth saying out loud rather than quietly
fixing:

- **The tibia is out by three errors.** R. L. Jantz and others showed that Trotter and Gleser measured the tibia by a
  protocol that did not do what it says, and later work leaves that equation out on its account. It is kept here because
  it is what they published, and the test asserts the disagreement rather than the agreement.
- **The radius is 37 mm short, and the ulna is right.** The two cannot both be mended: this ulna is 26 mm longer than
  this radius, which is about what a forearm does, so the two equations disagree with each other at this stature, not
  only with the bone.

That table is the body built to the men's ranges. Built to the women's, the same stature, the femur reads back 32 mm
short, and the whole of that 32 is this bone's own error carried through: the bone is 13 mm shorter than the women's
equation asks for, and that equation turns a millimetre of femur into 2.47 of stature. Nothing is left over for the
plan. The next section is how that came about.

### Built at another height

The table above is at 1750 mm. Measured the same way at every 50 mm from 1450 to 2000, the frame used to scale whole, so
a bone's length was proportional to stature and its line passed through the origin, while Trotter and Gleser's lines,
read the other way, have intercepts of 116 to 312 millimetres: a taller person's limb bones are longer than proportion,
not merely scaled. The agreement fell away on both sides, to 156 mm at 2000 mm.

![read-back error against stature: three ways of scaling the frame across, the two plans down](scaling.png)

So limb length is now affine in stature instead, and each segment follows its own bone. The factor comes from the
equations themselves — for a bone, the length its equation asks for at that stature over the length a plain scaling from
1750 mm would give — so it is 1 at 1750 mm by construction and nothing at that height moved. The tibia is left out,
as it is left out everywhere here: the shin follows the fibula, and falls back to the femur for a woman, for whom there
is no fibula equation here. `lifted()` in `form/atlas.cap` carries the legs in four zones: the shin to the knee by the
shin's own factor, the thigh from knee to hip by the thigh's, the pelvis whole (its own shape is not a limb's length,
and stretching it took the arch out of its band), and the trunk making up the rest so that the top of the head stays
where it was. The arms, which hang free, are stretched about the shoulder and then about the elbow afterwards, each by
its own factor divided by the trunk's, since `lifted()` has already carried them with the trunk.

| excluding the tibia | inside one standard error | worst |
|---|---|---|
| scaled whole | 34 % | 156 mm |
| one scale a limb | 59 % | 118 mm |
| one a segment | 66 % | 93 mm |
| and anchored to the man at 1750 mm | **69 %** | **78 mm** |

Per bone, the worst across the range falls from 137 to 80 mm at the femur, 125 to 3 at the fibula, 215 to 95 at the
tibia and 156 to 93 at the radius. The humerus is the one the second step was for: one factor could not serve a whole
arm, because its bones have their own slopes — 3.08 for the humerus, 3.78 for the radius, 3.70 for the ulna — and it
stayed at 118 mm; with the upper arm scaled on its own it falls to 23 mm. The ulna goes the other way, 66 to 75 mm, and
that is where this part of the method stops: the radius and the ulna lie side by side in one forearm, so they must share
a factor whatever their equations say, and the two cannot both be satisfied. What is left there is a disagreement
between the equations rather than between the model and either of them.

### The last step, and the one the arithmetic hid

The three steps above each divide a bone's wanted length by what that same plan's equation asks for at 1750 mm. That
makes every factor exactly 1 at 1750 mm — for both plans — and so a woman and a man built to the same stature came out
with limbs of exactly the same length, differing only in the pelvis and the girdles. The agreement at 1750 mm was not
evidence of anything; it was the normalisation.

The base skeleton is one body: a man's, at 1750 mm. So the denominator should be his, whoever is being built. With that
one change — `bone_for(b, 17500, false)` in `ratio_for` — a man at 1750 mm still does not move, and a woman's limbs are
scaled from his by however much the two sets of equations differ. At 1750 mm they differ by 12 mm of femur, hers the
longer. Her read-back, excluding the tibia, goes from 62 % to 69 % inside one standard error and her worst from 93 to
78 mm; his is untouched, as it must be. Her femur at 1750 mm goes from 51 mm short to 32, and what remains is the base
skeleton's own error, as the section above sets out.

Reading these equations that way needs care, and the direction is worth checking against something that is not a
regression at all, because they were fitted the other way round — stature on bone, not bone on stature — and inverting a
least-squares line is not what it is for. Two stature-matched sources agree with it:

- **ANSUR II**, 4082 men and 1986 women of the US Army measured in 2012, gives median trochanterion heights of 89.9 cm
  for men and 84.4 cm for women against median statures of 175.5 and 162.6 cm, so trunk-plus-head is 48.8 % of stature
  in the men and 48.1 % in the women — the women's legs relatively the longer by 0.7 % of stature, which is 12 mm at
  1750 mm. That is the same direction as the two equations and nearly the same size, from direct measurement of 6068
  people.
- **A stature-matched comparison** of men and women over 170 to 179 cm (Japanese sample, 1989) reports the lower limb
  longer in the women and no sex difference in the upper limb.

The contrary finding — that women have relatively shorter legs — is real but is a comparison at each sex's own mean
stature, where the women are 13 cm shorter overall; within a sex, taller people have relatively longer legs, and that
allometry is doing the work. What this library needs is the stature-matched comparison, which is the one that agrees.
The upper limb is the weaker case: ANSUR II is silent on it here and the Japanese sample found no difference, while the
equations give the women the longer radius and ulna. That shows in the figure, where her forearm bones end further from
the line than her femur does.

The arch below the pubic bones holds at every height: 694 to 772 thousandths for one build and 1117 to 1166 for the
other, inside their published bands at all twelve statures, with a test over the range.

Three warnings belong with the numbers rather than in a footnote. The equations are of one time and place — the men's
statures were measured at military induction in the 1940s, the women's are cadaver lengths from the Terry Collection
less 25 mm, from 63 bodies. A regression answers for a population and not for a person. And there is no equation here
for a woman's fibula: it is in the published table, but I could not get the two constants from a source I could check,
and a made-up constant beside five real ones is worse than a gap, so that one returns nothing at all.

## The dome of the diaphragm, and a measurement that was wrong

The last version of this file said the liver's dome stood 114 mm above the diaphragm's and the lungs reached 146 mm
below it. **Both figures were wrong.** `span_()` walked every lump of a solid, and a solid's lumps include the ones that
*cut* it: the liver's top is cut back by an egg whose own top is at 1300 mm, and the function was reporting that egg as
if it were liver. `span_()`, `pieces_()` and `greatest_length()` now count only the lumps that add, and the bones they
measure moved by at most 4 mm, so what is said above about the stature equations stands.

Measured properly, there was still something wrong, smaller and of a different kind. The liver's flesh topped out at
1204 mm and the diaphragm's at 1186, so the liver stood 18 mm into it. And the lungs were cut back at their base to a
dome of one shape while the diaphragm muscle was made from another — a dome topping at 1216 against a muscle topping at
1186 — so the lungs were shaped to a floor that was not there.

There is now one dome, in `organs/chest.cap`, and all three are made from it: the muscle is that shape hollowed, the
lungs are cut back to it so they rest on it, and the liver lies under its far side. At 1750 mm the diaphragm reaches
1018 to 1258 mm, the liver 1080 to 1204, the lungs 1156 to 1386. A test samples inside the dome and fails if any lung
flesh is there, and a second fails if the muscle and the dome drift apart. The dome's top sits just under where the
heart lies, which is what carries a diaphragm's central tendon.

A lung reaching below the dome's highest place is right rather than wrong: the dome falls away at its edges and the lung
follows it down into the recess there. That is why the test asks what is inside the dome rather than comparing the tops.

## Known limits

- **Not yet photorealistic.** The mouth and eyelids need the most work, and there are no pores or wrinkles.
- **Slow and grainy.** There is no use of a graphics card yet and nothing removes noise. Building the grid for a whole skeleton takes about twenty seconds on two cores, down from a hundred: a part is asked for its exact distance only where its own box is near the nearest surface, a block that holds no surface is filled with one safe number, and each block is worked through in eight corners that each ask only the lumps that can reach them. The pictures are the same to the byte as before those three changes.
- **Judged by eye:** the blood content, gloss and some pigments of each tissue; how hair lies; and how far two measurements of one spot may differ before it counts as change.
- **The nine head measurements** are round figures near the means of ANSUR II and NIOSH. They have not been checked against the tables, and nor has how much people differ, in `likeness`.
- **The twins are fitted to nobody and validated against nothing.** Their strengths are round textbook figures, tuned so that a rest comes out as textbooks describe one. They must never be used to choose a dose or a treatment.
- **What they leave out:** the circulation has no atria of its own and no exercise; breathing has no lung mechanics, no dead-space change and no acid-base chemistry beyond carbon dioxide; the kidneys have no salt, hormones or acid-base; sugar has no glucagon, liver stores or meals of different kinds; warmth has one skin for the whole body, still air and light clothes, and takes the wet-bulb temperature as two degrees under the air.
- Oxygen in thin air comes out lower than measured in people at that height, because nothing here lets the blood hold oxygen more tightly over days.
- How far bilirubin stains the skin is by eye.
- Blood is modelled at three wavelengths only. Light is not bent between tissues inside the body.
- **The pair of pictures draws the record, not the person.** `side_by_side()` renders the same spot at two visits in one frame from one camera, which is the comparison that finds the melanomas that never grow a feature of their own. What it draws is what was written down at those two visits — two sizes and two counts, laid on an invented piece of skin — and it is not the clinic's photographs and must never be put in their place.
- **The skin record keeps a count, not a picture.** A visit may now record how many colours and how many dermoscopic structures are in a spot, and `standing()` answers `Different` when that total moves even though the ruler has not, which is the measure Terushkin's slow-growing melanomas moved on. What it still cannot do is the thing that found most of them: of the melanomas excised after digital dermoscopy monitoring, 59 % developed no melanoma-specific feature and were caught only by putting the two images side by side. Two numbers are not two images, and nothing here keeps a picture to hold against another.
- `Alike` is reserved for a spot whose colours and structures were counted at every visit and did not move. Where nobody counted them the answer is `AlikeInSize`, which says only that the ruler agrees — a record measured with a ruler alone cannot report that a spot looks as it did, and this one no longer pretends to.
- The growth threshold is still by eye, but it is now bounded on one side: three quarters of slow-growing melanomas followed for a year grew less than 2 mm, so a threshold near 2 mm would miss most of them and 0.5 mm is kept well under. The other side — how far two careful measurements of one spot really differ, which decides how often a steady spot is called grown — wants a clinic's repeat measurements and is the one number that would most improve the record.
- The ankle comes up by 13 degrees, the population's figure, so heels leave the floor a little in a demi-plie where a dancer's would stay down. The arabesque penchee is wrong: the pelvis tips no further than it did in the battement it was measured in, so the leg behind stays low and the back folds instead.
- The skin record has no storage, pictures or privacy controls. Only made-up data belongs in it.

## Next

1. The face: lids that fold rather than a shell over the eye, teeth and a tongue in the opened mouth, a softer hairline. The expressions move the places the lumps are laid; they do not pull on the muscle solids in the atlas, which is what would let a face be driven from the muscles themselves.
2. The heart's valves, and the receiving chambers beating.
3. The organs moving: lungs that fill, a gut that works.
4. The other systems, one folder each. The reproductive system waits for David's decision on how it is to be shown.
5. The skin: the body map's figure is a mannequin of plain limbs, not a fitted body; the patch has no pores, no follicles and no fingerprint lines, and nothing yet draws a ruler beside it.

## The skin, and what a clinic does with it

A clinic watching moles keeps two things: a map of where they are, and a photograph of each one, taken again at every
visit and compared. `lib/skin` makes both.

![the body map and a patch of skin](skin.jpg)

`skin man|woman|third map ...` draws the map for any of the three bodies, and the figure is built to that body's plan,
because a map has to match the body it maps or a spot is marked in the wrong place. The figure is bare, as a clinic's
body map is: it has no face, no hair, no nipples, nothing below the waist and nothing of anybody. It is a place to put
marks.

The map is a plain figure: no face, no hair, no measurements, nobody. A test fails if its file so much as names the head
or the likeness code, because a map of somebody's moles must not become a picture of them. Each spot is placed from its
record alone — a site, a side, and how far across and down that site it lies — by aiming a ray from outside the body and
letting it come to rest on the skin. A spot is drawn as wide as it was last measured but never smaller than about
26 mm on the figure, since a four-millimetre mole on a figure a hand high would be a speck; the measured size stays in
the record, and that is what `standing()` compares from visit to visit.

A spot on an arm, a leg or an ear must say which one: the record refuses Middle there. On the head, the neck and the
trunk there is one piece of skin, and the side chooses its left half, its right half, or the whole width.

The close view is of invented skin. The colour is not painted: the spot is melanin and blood lying unevenly in the skin,
and the renderer works out what light comes back from it, so a darker spot is darker because there is more pigment in it.
The down that grows on nearly all skin is drawn as well, because it is in the clinic's photographs too.

Nothing here says what a spot is. It says where it is, how big it was, and whether it has changed. That is for a doctor.

### Two visits in one frame

![the same spot at two visits, drawn in one frame from one camera](pair.jpg)

The frame is sized from the larger of the two visits and used for both. That is the whole of it: let each visit choose
a frame to suit itself and a spot that had doubled would fill the same part of both pictures, so the one thing the pair
is for would be the one thing it could not show. The camera is one camera, and a test asserts that the two stages scan
the same box at the same spacing, which is what makes the pair worth putting side by side.

Each half carries a scale, as a clinic lays a ruler in the photograph: a white strip notched every millimetre and cut
right across every fifth, lying on the skin rather than held above it, where it would throw a shadow over the thing it
is there to measure. The camera looks straight down for the same reason a clinical camera does — an oblique view
foreshortens the ruler, and the moment a scale is in the frame somebody will measure off it.

Measured off its own ruler, the mark comes to 3.4 mm at the first visit and 7.8 mm at the second, against the 4.0 and
8.0 the record asked for. The shortfall is the same in both and is the spot's faded edge, which a threshold does not
count; a single spot measured the same way came to 8.07 mm against 8.0. What the pair shows is that the record
survives the round trip — written down, built, drawn, and measured back off the scale in the picture.

## A walk

![one step, in eight frames: the skeleton at eight moments of the gait cycle](walk.jpg)

`motion/walk.cap` gives a pose for any thousandth of a step, and `anatomy skeleton ... walking PHASE` draws it. The
right leg is the left leg half a cycle on, which is what walking is and not a thing to leave to chance; stance is the
first three fifths of the cycle and swing the rest.

The joints move both ways now. `skeleton/pose.cap` clamped every angle to `[0, most]`, so a hip could go forward and
never back and an ankle could lift and never push off — which is not a walk. A signed angle is now held to the range
of whichever movement it is: a hip goes forward about 130 degrees and back about 18, and those are different numbers
in the same table. A test walks the whole cycle and asserts no angle exceeds either range, so the walk the library
draws is the walk this file describes rather than one silently clamped mid-stride, and that both directions are really
used — a hip that only went forward would pass every range check and still not be walking.

**What it is.** A stylised walk, laid out on the angles each joint holds at the events the gait literature names, with
an eased curve drawn between them. The knee's two landmarks are the ones the literature states in numbers: about 15 to
20 degrees of flexion in early stance and near 60 at the peak of swing, and the test holds the curve to both.

**What it is not.** A measured waveform. The public datasets give their curves as files of a hundred and one points
per joint, and the papers that describe those datasets print them as figures without the numbers — the Fukuchi
dataset's paper states plainly that its angles are in the data files and not in the text. So the rest of the landmarks
are textbook values, and they are the part of this to check against a gait laboratory before anything is read off it.

**It goes somewhere.** `motion/travel.cap` carries the body by one rule: the foot on the floor does not slide. No step
length is set anywhere. It comes out of the bones and the angles, and so can be held against measurements:

| a man of 1750 mm | here | measured |
|---|---|---|
| step length, share of stature | 0.405 | 0.36 to 0.37 (Lau and others 2020, older adults) |
| speed, m/s | 1.29 | 1.14 (Lau), 1.43 (Bohannon and Andrews 2011) |
| rise and fall of the balance point, mm | about 22 | 27 to 48 (Orendurff and others 2004) |

Making it travel found three faults that a walk on the spot had hidden. The curve through the landmarks stopped dead at
each one, so the body stalled and slid back in the middle of a step; it is now a curve that never does. The foot was one
rigid piece and rolled over the tip of its toes; the toes now bend at the ball of the foot, by up to 70 degrees. And the
hips stayed level with the feet when they should lead them. How high the passing foot clears the floor was set by eye.

![a walk that travels, a leap, tiny steps on pointe, and down on to the knee](moving.jpg)

`anatomy skeleton TURN LEAN W H S B BANDS travelling N` shows one body at N moments of it.

**What it does not do.** The arms swing forward only. The shoulder can be carried back, but the studies of arm swing that
could be read give its whole width and not how much of it is behind the body, and rather than invent that the backswing is
left out. A walking person's arms go behind them; these do not.

## The muscles working the bones

![the bones and the muscles that work them, at four moments of a step](working.jpg)

`anatomy WHAT TURN LEAN W H S B BANDS holds` lists the fifty-two positions and `... holding N` poses the body in
one of them, turning it to that position's own facing. `anatomy working TURN LEAN W H S B BANDS walking PHASE` draws the skeleton with the muscles on each side that
cross a joint, each built again along its own attachments at that pose.

A bone is rigid and a muscle is not, and `skeleton/pose` had been treating them alike: it turns a part about a joint
when the part lies beyond it, which for a muscle that spans the joint means swinging it as one rigid piece, keeping
its length and parting company with one of its bones. Measured, a bent knee left the quadriceps behind in the thigh
with its tendon nowhere near the tibia it pulls on.

`motion/pull.cap` keeps each muscle as a line of attachment points rather than a finished shape, and every point names
**the bone it is fixed to**. That, and not where the point happens to lie, is what carries it: deciding by
height moved nothing at all, because a muscle and the joint it works are not at the same height. The biceps lies above
the elbow and so did its insertion, so a height test left the muscle standing still while the forearm swung away.

Correcting that exposed the real fault, which was anatomical. **The muscles did not cross their joints.** The biceps
ended at 1120 and the elbow turns about 1107; the quadriceps stopped at 520 and the knee is at 492; the calf began
below the knee instead of on the femoral condyles above it. Each stopped at its joint, and a muscle that stops at its
joint cannot work it — a bend lengthened the biceps. The ends are now on the bones themselves, read off the bones'
own extents: the radius reaches to 1088 so the biceps now ends at 1060, past the elbow and on the shaft.

With that, the lengths move the way they should. A knee bent ninety degrees shortens the hamstrings from 390 to 335 mm
and the calf from 460 to 430, and draws the quadriceps from 435 to 442; an elbow bent ninety shortens the biceps from
283 to 235. A shortened muscle is also thicker, since what it is made of has not gone anywhere: the belly is fattened
as one over the square root of its length, which is about eight per cent across a bent knee, and capped, because past
some point a belly meets bone and this says nothing about where it really goes.

The table is the same one `organs/muscles.cap` draws the resting muscles from, so the shape standing still and the
shape after the joints move are one muscle and not two drawings that may drift apart. A test asserts they agree.

**What this is not.** Nothing here is driven by a muscle: the
joints are posed and the muscles follow, which is the opposite of how a body does it. And the thickening is a volume
argument, not a measurement of any particular belly.

### Every muscle declared by its bones

Fifty-three a side, a hundred and six in all. The limb muscles are no longer groups but the muscles the groups are
made of: the four heads of the quadriceps, the four of the hamstrings, the four adductors, the two heads of the calf,
and the psoas and iliacus separately, since the psoas pulls on the lower back as well as the hip and the iliacus does
not. Added with them are the muscles the two arts actually turn on, which the table had none of: the deep six that
turn the thigh outwards and so make a dancer's turnout, gluteus minimus, the four of the rotator cuff, teres major
and coracobrachialis, the three that work the shoulder blade, and quadratus lumborum, which hitches the pelvis up on
its own side and is how a dancer finds degrees the hip itself has not got.

### Fixed to the bone, and staying there

David looked at the muscles and said they were not accurate and were not staying attached to the skeleton. Both were
true, and there were three separate causes.

**The attachments were shares of a box.** Each was written as so far along, across and in front of its bone's bounding
box. A shoulder blade or a hip bone fills very little of its box, so half the ends stood in the air: the serratus
anterior ended 67 mm from the shoulder blade, the iliacus and subscapularis 44 mm from theirs. All the origins and
insertions have been set again, from the tables of the Texas Tech anatomy department, as landmarks on this skeleton, and
each is then put on the bone's own surface when the body is built. The broad muscles were one line each; they now have
as many strands as they need, sixty more, so that a pectoral or a gluteus fans over the bone it comes from.

**Every rounded bone turned backwards.** When a limb moved, the middle of each egg or block in a bone went the right way
round the joint and the egg itself turned the other way about its own middle. A shaft made of tubes hid it. A hip bone, a
shoulder blade, a kneecap and the small bones of the foot did not: after a movement they no longer lay under the muscles
fixed to them, by up to 36 mm. The two tests of turning could not see it, because one turned a ball, which has no front,
and the other turned a thing there and back. A third now asks whether a turned solid is the same solid seen from a
turned place.

**Every belly was an upright egg.** It was drawn standing whatever way its muscle ran, which on a raised arm made a row
of spikes. A belly is now a spindle along its muscle's own line.

The test that would have caught this is there now. It puts the body in more than 120 positions: every joint at both its
ends, everything at once, the whole repertoire of both arts, the walk, the danced phrase, every jump and an open mouth.
In each, both ends of all 268 lines, left and right, must lie on the surface of their own bones, to a millimetre and a half.
The worst is 1.0 mm, which is rounding. Before the bones were turned the right way it was 36.

Correcting the places changed what some muscles do, and the changes agree better with what has been measured:

- The biceps' leverage at the elbow peaks at 46 mm near a right angle; about 47 was measured (Murray and others 1995).
- The supraspinatus leads the deltoid with the arm ten degrees out, 24 mm to 22, and the deltoid passes it as the arm
  rises. Ruckstuhl and others (2009) and Otis and others (1994) found the same.
- The obliques and the psoas help the straight muscle of the belly to bend the trunk. They were said here not to.
- The quadratus femoris draws the upright thigh in more than it turns it out.

What is still wrong: the hamstrings have 43 to 50 mm of leverage at the hip, where 61 was measured (Nemeth and Ohlsen
1985), because this hip bone's seat reaches 12 mm less far back than it should. A few lines cut the corner of a bone by
up to 8 mm. The obturator externus begins 24 mm from its landmark, where this hip bone has no surface to hold it.

### What each muscle does, measured rather than declared

A muscle's action is not a property to be typed beside its name. It follows from where the muscle is fixed and where
the joint's axis lies, and the same tendon-excursion method that gives a moment arm gives the action too, with its
sign: move the joint a little, and a muscle that has to pay out length is working against the movement while one that
is taken up is working for it. `moment_on()` returns that signed arm, `movers()` lists every muscle with leverage for
one movement strongest first, `what_it_does()` asks the question of a single muscle, and `worked_by()` answers it for
a whole position, so "what is working in an arabesque" comes off the skeleton and the attachments alone.

This is a check on the attachments as much as a fact about the body, and the test holds it to the anatomy. Nothing in
it is declared anywhere:

- The deep six all come out turning the thigh out, which is why they were added.
- What opens the thigh out to the side is the tensor and the glutes, all but the lower part of the great one.
- Exactly four straighten the knee, within a few millimetres of each other, because all four pull through one tendon
  over one kneecap.
- The supraspinatus has more leverage than the deltoid for starting the arm sideways, which is the textbook fact
  about how the movement starts, and the geometry produced it without being told. The two are close, and the
  deltoid passes it as the arm rises, which is the published picture.
- The calf and soleus point the foot at about 36 mm, against the 35 mm the Achilles tendon is measured at.
- The serratus and the rhomboids turn no joint of the arm, and report that rather than looking idle. What they do to the
  shoulder blade is asked for apart, with `on_the_blade()`: see "The arms".

Getting there found two faults that no earlier test could see, both of the same kind as the elbow: something true
under an assumption and false once the assumption changed.

**Every muscle on the right sat on the wrong side of its own bone.** `on_bone` measures across a bone's own box, so
one number means lateral on the left and medial on the right. The right tensor fasciae latae came out at z -10, all
but on the midline, where its mirror is -132, and the gracilis was exactly inverted. Both sides were built from the
one declaration, so the test comparing the muscle table against the atlas agreed with itself perfectly and saw
nothing. A test now requires each muscle on the right to be the exact mirror of its twin.

**The hip carried the hand.** A leg joint took everything below it on its own side, and a hand hangs below the hip:
the wrist bones sit at about 832 mm in a body of 1750 and the hip joint at 890. Twenty-seven parts went with the leg,
every wrist bone and every finger, in the walk as much as in a pose. It surfaced because the forearm extensors end on
a wrist bone, so opening the hip stretched them and they came out as a muscle with a 135 mm moment arm at the hip,
which is impossible. The leg band and the arm band are now exclusive.

### What the derived actions are not

A moment arm is leverage, not force. Nothing here knows how thick a muscle is, so the lists rank muscles by how well
placed they are and not by how hard they can pull. That is why the adductors and pectineus stand above the deep six
for turning the thigh out: they have as much leverage and far more bulk, but their rotation is incidental while the
deep six do nothing else. `what_it_does()` gives each muscle's chief action for exactly this reason, so a flexor with
some turning leverage is not mistaken for a muscle whose work that is.

### Muscles with parts that pull different ways

A single line can only ever have one action, and several of these muscles have parts that do opposite things. Four
are now given their parts, and the parts come out doing what the anatomy says - measured off the attachments, not
declared:

- **The deltoid in three.** Only the middle lifts the arm out to the side; the front carries it forward and the back
  carries it back. Through one line the arm had nothing at all that carried it backwards.
- **The chest's muscle in two**, which pull opposite ways at the shoulder: the part off the collarbone carries the arm
  forward, the part off the breastbone and ribs draws it down.
- **The great muscle of the buttock in two.** Its upper fibres pass above the hip joint and open the thigh out to the
  side; its lower fibres pass below it and draw the thigh in. Through one line it showed neither, and the list of
  what opens the thigh was short by it.
- **Gluteus medius in two**, which differ in rotation and agree in opening - which is why the whole muscle is named
  for opening and neither half is named for turning.

Splitting the deltoid corrected an earlier claim in this file, which is the second time a better drawing has done
that. Seventy-four muscles a side now, a hundred and forty-eight in all. The iliopsoas is the case where this was worst
and was corrected: its insertion was set 13 mm below the hip joint when the lesser trochanter is nearer 40 below, and
it came out chiefly a rotator. Lowered, it gives 27 mm of hip flexion, inside the published band, and flexion is now
its chief action.

`organs/muscles.cap` draws the resting muscles from this same table, and the test that compares the two now requires
them to agree within a millimetre rather than twelve, because they are no longer two drawings of one muscle: they are
one declaration drawn twice.

**What is still not declared this way.** The face, the neck, the trunk wall and the muscles of the eye are still laid
out as shapes in `organs/muscles.cap`, because they work the skull, the spine and the ribs rather than the limbs, and
none of those joints bends here yet. That is the next piece, and it is the one the arabesque wants: the degrees the
hip has not got are found in the spine, and until the spine bends the library can say where they must come from but
not what finds them.

## The spine, and the standard repertoire

Everything above was legs and arms. Every posture of classical ballet's standard repertoire is the back as much as
the legs - an arabesque, a cambre, a penche, and every epaulement - so none of them could be stated at all until the
spine bent. `skeleton/pose.cap` now bends it in three regions and three ways at each: forward and back, leaning to
either side, and turning. A region does not hinge at a point; the bend is shared among its own joints so the back
curves instead of folding.

The ranges are Celik and others (2023), who measured 300 healthy adults in three planes with a digital goniometer
under the same AAOS criteria as the rest of the table. The neck is theirs as measured. The trunk is not, quite: a
goniometer on the skin cannot tell the lower back from the chest above it, so what they report as lumbar is the whole
trunk's. The totals here are theirs exactly and the share each region takes is the one the anatomy gives - the lower
back does most of the bending, the chest most of the turning - so no number is invented and none is claimed to be
measured region by region.

`motion/ballet.cap` holds forty-six positions. The five positions of the feet, which are the same in every school.
The preparatory position of the arms and three more, after Vaganova. The eight directions of the body that Cecchetti
counts. The four arabesques of the Russian school - Cecchetti counts five and the French school two, and neither is
claimed here. Attitudes, retire, sur le cou-de-pied, developpes, grands battements, tendus and degages, plies,
releves, pointe, sous-sus, echappe, the three cambres, and a port de bras with the head turned.

A position is three things, kept apart because they fail apart. The limbs are angles of the joints. The back is its
own three bends. And the facing is neither: croise and efface are the same body turned to a different corner of the
room, and nothing in the body tells them apart, so the facing is carried beside the angles and handed to the camera.
That is also what lets a library of angles say something a photograph cannot - the legs of all four arabesques are
identical, and what names them is the arms and the shoulders.

### Sixty-nine muscles a side

The trunk and neck muscles are declared by their bones like the rest: the three columns of the erector spinae and the
multifidus under them, the four layers of the belly wall, the three parts of the trapezius, the sternocleidomastoid,
the splenius, the scalenes and the longus colli. They were shapes before, and did nothing, because there was no spine
for them to work. Their actions are measured, not declared, and the test holds them to the anatomy: the erector
spinae arch the back and the rectus abdominis alone bends it forward; the two oblique muscles turn the trunk opposite
ways, the inner to its own side and the outer to the other, which is the whole point of their fibres running opposite
ways; the sternocleidomastoid turns the head to the other side; the splenius is the strongest thing that arches the
neck. The muscle that wraps the waist without working the spine reports exactly that.

The measurement also corrected something. The levator scapulae was expected to do nothing, like the rhomboids and the
serratus, since this body does not move the shoulder blade on the ribs. It turned out to lean and arch the neck,
which is what it is described as doing when the blade is held - the spine bending is what let it show.

### Three faults the spine turned up

**Ribs are carried by the vertebra they join, not by where they hang.** A rib slopes down and forward far enough that
the lowest ones have their middles below the joints of the chest entirely, so judged by height they stayed behind
while the vertebrae above them turned. The muscles of the belly run from the pelvis to those ribs, so every one of
them came out unable to turn the trunk at all. The breastbone, collarbone and shoulder blade ride the same way.

**The limbs must be posed before the spine, not after.** Bending the spine first mixes two frames: the limb pivots are
resting positions, so an arm already carried forward by a fold would then be swung about a shoulder no longer there.

**And which parts a bend carries is decided from the resting body**, because belonging to the chest or to an arm is a
fact of anatomy and not of the pose. Deciding it from the moved boxes was the same mistake again - after the lower
back had bent, the shoulder blade had dropped below the topmost joint of the chest and took two of its three turns
while the hand, carried as part of the arm, took all three. The arm grew by three centimetres.

### A phrase, rather than a set of places

The repertoire is a set of positions, and a dancer is judged as much on the passing between them as on the arriving.
`motion/dance.cap` takes a list of those positions with a time against each and carries every angle the body has -
the five of each limb in the walking plane, the three that leave it, the nine of the spine, the pelvis's tilt and the
facing - from one to the next by the same easing the walk uses. `anatomy ... dancing PHASE` draws it. The phrase
that is there goes from fifth position through the cou-de-pied and retire, out to a developpe a la seconde, back
through attitude to a first arabesque, and closes in tendu derriere - and every position in it is one of the
repertoire's own, so a phrase cannot drift away from the vocabulary it is made of.

Nothing is interpolated that the body cannot do. Each angle is still clamped when the pose is built, not at the
keyframes, so a phrase cannot smuggle the body through a place it could not stand in - which is the obvious way such
a thing goes wrong, a path drawn between two legal poses passing through an illegal one. A test checks that no
moment of the phrase asks a joint for more than the keyframes already asked for.

The standing leg does not fade from one leg to the other, because there is no such thing as half a standing leg and a
pelvis tipped on a leg that is only half holding the body up would tip it nowhere real. It changes over at the middle
of a transition with the tilt faded out and in around it, which is what a dancer does as the weight goes across.

**Showing that nothing jumps needed no threshold in the end, which is the part worth keeping.** How far a part moves
between frames measures speed, not smoothness: a fingertip at arm's length really does travel seventy millimetres in
a hundredth of a phrase when the shoulder swings seventy degrees, and that is a port de bras, not a fault. What tells
them apart is how the second difference behaves as the frames are taken closer together. Across a jump in position it
stays the same size however fine the sampling; across a corner, where the body changes speed suddenly but not place,
it falls away in proportion to the spacing; across smooth motion, with the square of it. So the test is that halving
the spacing at least halves the measure, and it holds whatever the dance.

Measured that way the phrase has no jump and one corner, and the corner is honest: it sits where the pelvis's tilt
comes off the end of its range as the body comes down out of the arabesque. A joint held at its limit stands still
and then moves, which is a change of speed and not of place. The same measurement found a corner that was not
honest - the tilt had been faded out and in as two straight runs, which meet at a corner in the middle, and the
working toe showed fourteen centimetres of it at exactly the halfway mark. Easing each half fixed it.

### One door into a pose

A pose is now opaque and its limbs can only be read through `limbs_at()`, which works the pelvis's tilt in and works
out that tilt for itself rather than being handed it, because a caller that can pass the tilt can pass nought.

That is not tidiness. Four separate faults in this library have been the same fault: something read the body
directly and missed what the poser knew. The joints all sat at z=0, which was invisible until a limb swung sideways
and the arm pivoted at the spine. The hip carried the hand, because a hand hangs below the hip. The ribs were judged
by the height their middles hang at rather than by the vertebra they join. And the pelvis's tilt, taken up at the
standing hip, was missed by three readers in turn. Each was found by measurement, late, and each could have been
prevented by there being one way in.

Closing the door found a fifth immediately. The muscle-carrier fetched the tilt - the limbs above it need the value -
and then never applied it to the point, so in a tilted pose the bones turned about the standing hip and the muscles
stayed behind. A compiler warning that the value was never used is what showed it. A test now checks that no muscle
is further from its own bone in any pose than it is standing still, and that test fails if the pelvis is taken back
out of the carrier.

It also corrected a number this README had just reported. With the spine's landmarks carried properly by the pelvis,
an arabesque's lower back is not held by the belly after all: the two effects nearly cancel there, as above.

### A trained dancer, and where the training actually shows

Every judgement above is against an ordinary body's ranges. `trained_range()` is a second table holding what has been
measured separately in classical dancers, and `can_do_as(..., trained)` judges a position against it. It is a second
table and not a multiplier on the first, because the differences are not where the folklore puts them.

**The ankle is transformed.** Ballet students were measured at ninety degrees of plantarflexion against fifty-five in
non-dancers, and elite dancers are reported past a hundred through the whole range of the joint. That fifty-five is
within a degree of what this library already held from Soucie, which is some check on both tables at once.

**The hip is barely changed.** Professional dancers' passive external rotation averages about fifty degrees against
the forty-five a reference table gives anyone - and one study found dancers with *less* hip rotation than their
controls.

Run across the whole repertoire, that comes out as a single clean result. **A dancer's ranges open exactly three
positions, and all three stand on the toes:** sur les pointes, sous-sus and the echappe. Not one position that runs
out at the hip is opened by them. Every arabesque, every position behind, the developpe and the grand battement to
the side stay exactly as short as they were.

Which is the whole argument of this part of the library, arrived at from the other end. A dancer's turnout is not a
dancer's hip, and a dancer's arabesque is not a dancer's hip either: the degrees come from below the hip in the one
case and from the pelvis and the back in the other. The measurements say so, and now the library does too.

The foot coming *up* is left out of the trained table on purpose, though dancers are reported to have more of it. The
dancer figures for it come from a weight-bearing lunge and are near thirty degrees where this table holds about
thirteen from a goniometer, and those are not the same measurement. So a demi-plie is still short here for a dancer,
and the reason is that no comparable figure exists - not that a dancer cannot do one.

The body is never re-posed for a trained verdict, and the drawing is always of an ordinary body. What a trained
verdict answers is "could a dancer reach this", which is a different question from what is drawn, and the two are
kept apart on purpose.

### What the repertoire is not

The positions are tested by where they put the body, not by the angles typed into them, because a position can be
typed correctly and still put the foot in the wrong place. That test found three: a tendu and a degage written at the
same angle, so they were one position twice; both written past what the hip can reach, so the clamp made them one
position again; and an arabesque arched without being tipped forward, which simply leans the body backwards and
throws the arms over the head.

The body is rooted at the pelvis and there is no floor under it. So a releve turns the foot about the ankle in place
instead of carrying the body up, and the toe goes below where the floor would be. What is true either way is the
angle of the foot, and that is what the test asks for.

### The pelvis

The pelvis now tips, and it is what an arabesque is mostly made of. It is neither a joint of the spine nor one of the
hip: it is the whole pelvis turning on both hip joints at once. Standing, people rest at some eleven to thirteen
degrees of anterior tilt and active movement reaches about twenty-one anterior and about nil posterior, so from where
a body stands there are some ten degrees forward and twelve back, and those are the figures here.

In a body rooted at the pelvis, tipping it is two movements that have to cancel. The standing hip takes up the tilt
as flexion, so the standing leg stays under the body; and the whole body is then turned back by the same angle, which
tips the trunk forward and carries the working leg further behind than its hip alone could reach. A test checks that
they cancel to within four tenths of a millimetre, because if they do not the standing foot walks about the floor.

The pelvis also hitches up on one side, which is how a leg carried out to the side gets above what the hip alone
gives. That figure is derived rather than measured and the library marks it as such: what is measured is the share,
since in a battement a la seconde the ratio of hip to pelvic movement in that plane is 2.6, so with the forty-five
degrees of abduction this table already holds the pelvis supplies about seventeen. It is a figure for how a movement
is divided, not a reading of how far a pelvis will go, and `from_a_population()` says so.

It makes the difference it should. The legs to the side now rise in the order their names say - tendu ten degrees
between the thighs, degage forty-three, developpe fifty-two - where before the hip pinned every one of them at the
same forty-five and a tendu was barely distinguishable from a grand battement. And the verdict names the pelvis's
share instead of reporting a bare shortfall at the hip, which is true of the hip and misleading about the position.

**An arabesque is hip and pelvis and back together and is none of them alone**, which is why dancers measure it as the
angle between the thighs rather than at any joint, and why that is the measure here. A dancer's arabesque is reported
at ninety degrees between the thighs. This body reaches twenty-seven: seventeen from the hip, which is all the
extension a hip has, and ten from the pelvis, which is all the forward tip an ordinary one has. Without the pelvis it
is seventeen. The remaining sixty-odd degrees are beyond both, and the library says so rather than drawing a leg
where no joint could put it.

The arabesque's back was rebuilt on the measurements too, and the measurements disagreed with what had been guessed.
It had been written as a forward fold with an arch on top. In dancers it is lumbar extension of twenty to twenty-five
degrees, leaning about twenty degrees towards the raised leg and turned about ten away from it (this file had
the lean the wrong way at first: see "Standing up in it") - the forward line of the body is not the back bending at
all, it is the pelvis. The guess had the sign of its largest angle wrong. A leg carried out to the side has its own shape and it is not the arabesque's: about twelve degrees of lumbar flexion,
sixteen of lean and fifteen of turn.

**Three places in turn had to be corrected for fetching the limbs themselves instead of asking for them.** The tilt is
taken up at the standing hip, so anything that reads a pose has to read it through the one function that knows that -
and the bone-poser, the muscle-carrier and the joint-position reader had each helpfully fetched `p.left` directly.
The third was found by arithmetic: the angle between the thighs came out at seventeen degrees when hip and pelvis
should have summed to twenty-seven.

## Positions, and whether a body can take them

`motion/form.cap` holds eighteen positions: the six of Wing Chun's Siu Nim Tao, its first form, and twelve from
classical ballet, from first position to a held developpe. `can_do()` answers whether a given body can take one, and
the answer is in two parts that can fail separately.

**Flexibility** is whether the joints will go that far. Every angle is clamped against that body's own published range
before anything moves, so the verdict names the joint that ran out and the degrees it ran out by.

**Strength** is whether the muscles will hold it there once gravity is pulling. Until now a pose was only a set of
angles and the body could hold any of them for nothing, because nothing pulled on it. `motion/weight.cap` adds the
weight: segment masses from Dempster's eight cadavers as Winter tabulates them, each segment's centre of mass carried
through the pose with the joints, and the turning force that leaves on every joint it hangs from. A leg lifted to the
side is the same hip angle whether it is held or swung through, and only the first is a test of strength.

### What this answers that a single number cannot

Every position in the first form is within reach and within strength for an ordinary 39-year-old man. Nothing in it
asks a joint for more than an ordinary person has: it is held, not stretched into, and what makes it hard is holding it
for minutes, which is endurance and is not what a maximum torque measures.

Every ballet position runs out at the hip, and the interesting part is *how*. First position wants ninety degrees of
turnout on each side, a hundred and eighty in all. A hip does not do that and is not meant to. Measured in professional
dancers, bilateral hip external rotation supplies about forty-nine degrees of turnout, roughly a third of it, and the
rest comes from the knee, the shank and the foot. So the hip here is asked for everything it has and the leftover is
reported as the share that must be found below it — which is the number the injury studies count, since dancers whose
standing turnout exceeds their own passive hip rotation report more injury. Conflating the foot's turnout with the
hip's is the commonest error about ballet, and keeping them apart is most of the value here.

The others run out at the joint each is known for: pointe at the ankle, which is asked to point about thirty degrees
further than an ordinary one goes; developpe a la seconde at the hip, forty-five degrees short at ninety and
seventy-five short at a grand battement to a hundred and twenty; arabesque at the hip again, twenty-eight short, which
in a dancer is found in the spine. None of these is a fault in the body or in the model. Each is a statement of where
the degrees have to come from instead.

A position can also pass one gate and fail the other, which is why they are kept apart: holding a leg out at
forty-five degrees needs about 26 N.m at the hip against the 85 N.m an ordinary man of this weight can make, so it is
comfortably within strength while ninety degrees is well beyond range.

### What the back is holding up

Until now only limbs were weighed, so the positions that are mostly back - the cambres, the arabesques, the penchee -
were judged on range alone and had no strength gate at all. The spine now carries weight too: the blocks of the
trunk, from Dempster as Winter tabulates him (the head and neck 81 thousandths of the body, the chest 216, the belly
139), with both arms, each weighed at how far its centre of mass lies in front of the spine or behind it.

**The sign is the useful part.** A limb's load is a magnitude; the spine's is not. Positive is weight in front of the
spine, held by the muscles that arch the back; negative is weight behind it, held by the muscles of the belly. A
cambre back is the case that shows why: unsigned it read as heavy work for the extensors, when an arch carries the
weight over and behind the spine and from there the belly holds it. An arabesque is subtler still and comes out both
ways at once - the arched lower back held by the belly, the chest tipped forward over the standing leg held by the
back.

Getting the sign right also corrected a claim this README made. It said that standing upright asks some thirty
newton-metres of the back because the spine runs down behind the trunk's weight. The thirty was an artefact of
summing magnitudes that should have cancelled, and the spine's landmarks were on the midline rather than on the
vertebrae, so the load sat exactly over itself. Read off the vertebrae and signed, standing with the arms down costs
the back a newton-metre or two, which is why it can be held all day. Holding the arms out to the side costs
about three and rounded in front about nine, and reaching forward nearly twenty - small beside a bend, but not nothing, and
it is why a long port de bras tires. Overhead costs the least of them, since the arms are then over the spine.

Strengths are the review's figures for isokinetic trunk strength: a mean of 208 newton-metres in extension and 176 in
flexion, with other work reporting 152 to 453 and 99 to 263 in the upright posture. The spread between studies is
wider than for any limb here, and these are a cohort's means and are not scaled to this body. One figure stands for
the whole trunk because that is how it is measured - no study here separates the lower back from the chest - and the
neck is given none at all rather than a share of one.

**And the finding.** A penchee, the heaviest thing in the repertoire for the back, asks about 68 newton-metres of a
trunk that can make 208. Every position in the repertoire is comfortably inside it. So what makes these positions
hard is reaching them and not holding them: the difficulty of a cambre is its range, not its load. That is the exact
opposite of Wing Chun's first form, where every position is within reach and all the work is in the holding. Two
arts, two gates, and the library can now say which of them each position runs into.

### Where the numbers come from, and which kind each is

The eleven walking-plane ranges are Soucie and others (2011), measured in 674 healthy people, and differ by sex and
age. The five that leave that plane — the hip opening, turning in and out, and the arm lifting sideways — have no study
of that sort here, so they are the reference values the American Academy of Orthopaedic Surgeons publishes: conventional
figures for a healthy adult, not the average of any population. They do not vary by sex or age and nobody should read a
difference into their not doing so. `from_a_population()` says which kind a movement is so a report can mark it.

Strengths are the same mixture, marked the same way. The knee is Neto and others (2021), pooling 411 studies and 13,893
people, and the hip held out to the side is Thorborg's normative isometric values; both are newton-metres for each
kilogram of body mass, so they follow this body's own weight. The shoulder and elbow are Danneskiold-Samsoe and others
(2009), 178 healthy people, as that cohort's means in newton-metres, *not* scaled to this body — so a light person is
credited with more than they have. The hip held behind and the ankle have no figure here at all, and asking for one
returns nothing rather than a guess: arabesque and attitude accordingly report what holding them would take and say
that no strength is on record, instead of passing or failing them on an invented number.

### What this is not

The demand is worked out at the position the body can actually reach, not the one that was asked for, so a battement
to 45 degrees, a developpe to 90 and a grand battement to 120 all report the same load: the hip stopped at 45 in each.

Only a limb hanging free is weighed. A leg holding the body up carries everything above it, which this does not reckon
at all, so a standing leg is marked and no number is given for it rather than one that is far too small. That is why a
plie, which is mostly a question of what the knee will hold, gets a verdict on range alone.

The ranges in the drawing are what an ordinary person has. A trained dancer's are a second table, above.

## The muscles driving the joint

`motion/drive.cap` takes an effort for each muscle, from nothing to all it has, and answers the angle the joint comes
to rest at. A body does not choose an angle: muscles pull, and the angle is wherever the pulls balance.

The moment arm is got the way it is got in people — the tendon excursion method: move the joint a little and see how
much the muscle pays out, r = dl/dθ. Nothing about it is assumed. It falls out of where the attachments are, so it is
a check on the skeleton rather than on a number typed into the library. Against the published measurements:

| | this model | measured |
|---|---|---|
| biceps at the elbow | 39 mm, peak near 80–90° | 47 mm, peak near 90–100° |
| patellar tendon at the knee | 36 mm, peak near 20° | 40–60 mm, reported peak near 45° or near full extension |
| knee flexors | 44 mm | about 40 mm for semimembranosus |

**The kneecap turned out to matter more than anything else here.** Run straight from femur to tibia, the quadriceps
passes almost through the knee's axis and its moment arm collapsed to 5 mm at half a right angle — the very angle
where a measured one is near its largest. That is the patella's whole function: it holds the tendon away from the
axis. The kneecap in this skeleton sits 42 mm in front of the knee's axis, which is what the published patellar
tendon moment arm is, and routing the tendon over it takes that 5 mm to 29. A muscle with no moment arm cannot work
its joint at all, so nothing downstream would have meant anything.

**What it does not do, and this is the honest part.** The answer is a switch, not a dial. Ask more of the biceps than
the triceps and the elbow closes to the end of its range; ask less and it stays straight; there is no interior angle
it rests at. That is not a bug in the arithmetic, it is what these ingredients give: the flexor's moment arm grows as
the joint closes while the extensor's falls away, so once the flexor is ahead it gets further ahead. The length-tension
curve is in there and does not save it — the biceps shortens by only a sixth over the whole range, which costs it
about a tenth of its force, against a moment arm that quadruples.

What is missing is load. A real limb is held at an angle by the weight it carries and by reflex control, and with
neither of those a pair of antagonists has nothing to settle against. Gravity on the segment, with the published
segment-mass fractions, is the next piece, and until it is there this part of the library says which way a joint goes
and not where it stops.

## What a range of movement lets somebody do

Everything above asks what the body can be posed into. A clinic asks the reverse, and it is the question a
measurement is taken for: this person's knee bends to ninety-five degrees — what does that stop them doing?

`lib/clinic/reach.cap` answers it. A range on its own means nothing to anybody; a range set against the published
norm for that age and sex, and against what ordinary daily tasks were measured to take, is a report. Both halves are
measured things, so the comparison is not between a measurement and a guess. The task figures come from studies that
put goniometers on people while they did the thing: Laubenthal, Smidt and Kettelkamp (1972) on thirty normal men
going up and down stairs, sitting, tying a shoe and lifting, who concluded that those activities between them want
more than ninety degrees of knee flexion; and Rowe and others (2000), who found walking and slopes under ninety,
stairs and chairs between ninety and a hundred and twenty, and a bath about a hundred and thirty-five.

Asked about a knee measured at 95°, with nothing else measured, it reports:

    walk on the level      within reach
    climb stairs           within reach
    go down stairs         within reach
    sit down in a chair    within reach
    rise from a chair      within reach (by nothing to spare: the task wants 95.0)
    tie a shoelace         short by 11.0 degrees at the knee
    get into a bath        short by 40.0 degrees at the knee

against a norm for a man of forty of 137.7°, so the clinic's own figure is a shortfall of 42.7°. The norm alone does
not say what that costs him; the task list does, and it says that most of ordinary life is intact and the last two
items are not.

Three things in this file were written by the compiler rather than by me, and all three were improvements.

**The shortfall, not the verdict.** The function began as a list of the task names out of reach. CWE-252 counts a
struct's fields one at a time, and it objected that the list dropped the two numbers the previous step had gone to
the trouble of working out. It was right: a shoelace out of reach by two degrees of knee is a different clinical
picture from one out of reach by forty, and the first comes back with a few weeks of work.

**Nothing discarded.** The second version built a record for every task and kept only the failures. It objected
again, to the throwing away, and was right a second time — within reach by half a degree is worth seeing, and a list
of only the failures hides how close the rest came. So every task is reported and a shortfall of nought means
reached.

**The joint that limits it.** Taking the worse of two joints by an if-statement leaves the other joint's record unread
on one branch, which CWE-252 counts as ignoring part of a result. The branch that drops a field is exactly where a
shortfall goes missing from a report, so the comparison is a named helper taking both, which reads both.

### The upper limb, and a caveat that has to travel with the number

The clinic began with the lower limb, where the task figures and the norms are about the same axis and the
comparison is an equality. Kawai and colleagues (2025) measured healthy adults doing six seated tasks, which brings
in washing, eating and drinking: elbow flexion peaked at 122.3° washing the face and 127.9° washing the back of the
head, and forearm pronation reached 68.9° washing the top of the head. Those go straight against the elbow and
forearm norms the table already holds.

The shoulder does not. What that study reports is *thoracohumeral elevation* — the arm raised in whatever plane the
task happens to use — and the range table holds flexion and abduction, which are two particular planes. Setting
105° of elevation against a shoulder's abduction figure says roughly the right thing and does not say it exactly.

The choice was to leave the shoulder out of the clinic or to let it in with a caveat, and a report that cannot
speak about shoulders is worse than one that speaks about them with a caveat attached — **provided the caveat
travels with the number**. So it is a field, not a comment in the source: every task carries whether its figure is
plane-matched, the report carries it through, and a shoulder line says so where it is read. A caveat written only
in a comment protects the author and not the reader.

That field also fixed a test that had been passing vacuously. `Task` already carried a flag saying the task was a
lower-limb one, and the test asserted it of every task — which was true of all twelve and therefore checked
nothing, for as long as there was nothing else in the list. The moment the upper limb arrived that assertion
failed, which is the only reason anybody looked at it. The test now counts both kinds of each flag, so neither can
go back to being true of everything unnoticed.

### What the task list is for

An elbow stiff at 125° is 19.6° below the norm for a man of forty, which sounds like very little. What it costs is
specific: he can wash his face and eat with a spoon, and he cannot reach the back of his own head. That last is the
complaint people actually bring to a clinic, and the 19.6° figure does not contain it. This is the whole argument
for the task list — a shortfall reads as nothing until it is set against the one task that wants the part of the
range that is missing.

### Nothing measured and nothing published is not a finding

The range table stops at sixty-nine, because the population Soucie and colleagues measured stopped there, and past
that it gives no norm rather than a guess. My code turned that honest refusal into a shortfall equal to the whole of
what each task wanted — so a woman of eighty, with nothing measured, came back unable to walk, climb stairs, sit
down or stand up. It was caught only because a test printed the list and it was plainly absurd.

That is the same fault this library has produced at every turn, in a new place: a reader that quietly supplies a
number where the body supplies none. The joints' z, the hip carrying the hand, the ribs judged by height, the pelvic
tilt missed by three readers, the muscle carrier — and now a missing norm read as zero movement. The fix is a
`known` flag that every consumer must read, and a test that fails if it is taken away. A clinical report has three
states, not two: within reach, short by this much, and cannot say. The third is the one that gets dropped, and it is
the one whose absence does harm, because a report that says a person cannot walk will be believed.

A measurement still answers for somebody of eighty, since it is a measurement of them and owes nothing to a table.

### What the numbers said, against what I expected

I wrote the test for this expecting an older woman to be the one who falls short of a bath. She clears it. Women's
knee flexion is the greater at every age in the CDC figures, and it is a man of sixty-five who falls short of exactly
one task in the list — getting into a bath, by 2.1° — which is the task that gets grab rails fitted. I had the test
the wrong way round until the numbers said so, which is the fourth claim in this README that measurement has
corrected rather than confirmed.


## The pelvis, and the fifth reader that missed it

I said three times in this file that the transverse plane of the pelvis was the gap I could not close, because the
only figure I had was a hip-to-pelvis *ratio* and deriving a range from it would be guessing dressed as arithmetic.
That was the wrong place to look. Bronner and Ojofeitimi put a five-camera system on seventeen advanced dancers
doing a grand battement to the front, the side and the back, and reported the peak angular displacement of the
pelvis itself, in all three planes, in degrees. The ratio was never needed.

At the peak of a battement derrière: anterior tilt 26.4°, obliquity 64° toward the standing leg, and a turn of 71°
away from it — the largest of the three. At the peak of a battement devant the pelvis goes the other way in two
planes of the three: tilt 30.5° backwards, turn 23.9° *toward* the standing leg. Those opposite signs are now a
test, because three sets of figures transcribed into the wrong directions would be invisible in any single pose.

### The poser had never used the trained table

Finding a place to put the figures turned up something worse. The range table has had a trained column since the
ballet work began, but the clamp the poser uses consulted only the untrained one. So the verdict beside a pose could
say a dancer reaches a position while the poser drew an ordinary body failing to reach it, and nothing compared the
two. Every pose now carries whether it is a trained body, and the same flag decides every joint in it.

### Three rotations are not three numbers

The pelvis turns on the standing hip, and the standing leg has to stay under the body. The old way of arranging that
was to give the standing hip the same angle back, so that the two cancelled. That works for one rotation and for no
more than one. With a dancer's tilt, obliquity and long-axis turn all asked for at once, the three did not cancel
and **the standing foot came out 86 centimetres off the floor**.

The fix was to stop compensating. The pelvis rotates about the standing hip, which is the one point any rotation
about it leaves fixed, so the standing leg can simply be left out of the rotation: the femoral head stays in its
socket and the foot stays exactly where it was, for any three angles whatever. That is now a test, on all three
coordinates of the standing toe.

The same arithmetic shows up again in the result. The pelvic turn on its own adds nothing at all to the angle
between the thighs — correctly, since it turns about the body's long axis and the standing femur lies along that
axis, and a rotation about an axis cannot change the angle a vector makes with it. What it does instead is carry the
working leg 169 mm further behind the body, which is what takes a leg from out to the side to behind: height and
direction are different questions and the pelvis answers them with different movements. But *composed* with the tilt
and the obliquity it does change the angle, because once the pelvis has tipped, the long axis is no longer the
body's vertical. Both are in the tests, because either alone reads as a contradiction.

### The arabesque figure was partly an artefact

Taking the cancelling trick away made the angle between the thighs stop responding to the pelvis at all. That is how
the fifth instance of this project's recurring fault came out: `joint_posed`, which every measurement of a posed
joint goes through, applies the limb joints and **never applied the pelvic rotation at all**. `stood` applies it;
`moved_on` applies it; this one did not.

It was the worst of the five, because it did not merely misplace a part — it decided the number this file reports.
The pelvis reached the measurement only through the back door of the cancelling angle at the standing hip, so the
**27° I reported for an arabesque was 17° of working-leg extension plus 10° of the standing leg being swung
forward**. That is not what anybody means by the angle between the thighs and not what a dancer is measured on. The
honest figure for that body was 17°.

With the reader fixed and a dancer's pelvis in place, the arabesque reaches **52°**, against the 90° dancers are
measured at. The hip gives 17 of it and the pelvis the other 35.

### What the spine load claim cost

This also killed a finding. This file used to say that in an arabesque the arch carrying the trunk back and the
pelvis tipping it forward very nearly cancel at the lower back, so that a position which looks like hard work asks
for a few newton-metres — less than standing with the arms out. That was true of the body it was measured on, which
was an arabesque attempted on a pelvis clamped to the ten degrees an untrained one has. It was never true of a
dancer. With the measured pelvis the forward tip wins outright and the lower back carries **61.7 N·m**, several
times what standing with the arms out costs.

A number is only as good as the body it was measured on, and a silently clamped joint changes the body without
changing anything you can see.

### The one assumption, stated

These figures are the peak of a grand battement derrière, which is a kick, and nobody has published the pelvis of a
*sustained* arabesque. Using the one for the other assumes an arabesque is the end of a battement derrière held
still. That is what it looks like and is not what anybody measured. The repertoire now also holds the grand
battement itself, in all three directions, so the numbers sit where they were taken; the arabesque borrows them and
this paragraph is the loan note. They are not quietly scaled down to make the drawing look more like the arabesques
in photographs, because a number fitted to a picture has stopped being a measurement of anything.


## The muscles that move the pelvis

The pelvis now moves the whole body, and until it was handed to the derived-action machinery as a joint, no muscle
in this library was credited with moving it at all. It is joint 8: tip, hitch and turn on its three axes, measured
by the same tendon-excursion method as everything else. Nothing is declared. These are the strongest lists:

    hitches the free hip up     tensor fasciae latae 41 mm · gluteus medius, front 40 · gluteus minimus 39
                                gluteus medius, back 31 · gluteus maximus, upper 28
    drops the free hip down     gracilis 123 mm · adductor longus 93 · semimembranosus 85
    tips the pelvis forward     rectus femoris 45 mm · sartorius 41 · adductor longus 37 · psoas major 28 · iliacus 27
    tucks the pelvis under      semimembranosus 86 mm · semitendinosus 77 · biceps femoris, long head 68

The first is the one a clinic tests by name: the hip abductors of the standing leg are what hold the opposite hip
up, and a weak gluteus medius letting it drop is Trendelenburg's sign. The third and fourth are the pair every
account of posture is built on — hip flexors tip the pelvis forward, hamstrings tuck it under, which is why a tight
hamstring flattens the lower back. None of that is written down anywhere in this library. It falls out of where the
muscles are attached, and it is therefore a check on the attachments rather than a fact about the body.

### An empty list was worth more than a plausible one

The first run of this sweep returned **nothing at all** — not small numbers, no rows. The pelvis turns about the
standing hip and leaves that leg alone, so a muscle running from the pelvis to the standing femur has one end
moving and one fixed and changes length, while on the free side both ends move together and nothing changes. The
muscles that move the pelvis are the standing leg's, which is a prediction of the geometry and not a decision taken
anywhere.

But `movers()` examines only the left-hand muscles, because for every limb joint the right is the mirror of the left
and looking at both would say the same thing twice. **Standing on one leg is not mirror-symmetric.** With the right
leg standing, the one side being examined was the side that does not move. A sweep that returns nothing is worth
more than one that returns something plausible: an empty list cannot be read past.

### Two questions, two sweeps

Folding the pelvis into the general what-does-this-muscle-do sweep made `chief_of` report a pelvic movement as the
chief action of the deep six hip rotators, because the pelvis swings on a long lever and the arms come out large.
That is not wrong arithmetic; it is a wrong question. A muscle that moves the pelvis is not doing a second thing —
it is doing the same thing at the same joint with the other end held still. The gluteus medius that opens the thigh
out to the side when the foot is free is the gluteus medius that holds the opposite hip up when the foot is on the
floor, and which of the two a textbook calls its action depends only on which end is moving. Asked what the
piriformis does, the answer wanted is what it does to the thigh. Asked what holds the pelvis level while a person
stands on one leg, the answer wanted is the other list. So there are two sweeps.

### The arabesque: the published parts do not come to the published whole

The gap I left named last time is now closed, and it closed against the answer I expected. Both joints that can make
the angle between the thighs have been measured separately in dancers:

    the hip's extension          23.5° ± 9.95, prone, 17 advanced dancers                 (Zaback)
    the pelvis's anterior tilt   26.4° ± 7.1, at the peak of a battement derrière         (Bronner and Ojofeitimi)

Fifty degrees between them, before any question of how rotations compose. A dancer's arabesque is reported at
ninety. This body, given a dancer's hip, a dancer's pelvis in all three planes, and a dancer's ankle, reached
**47.7°**. It now reaches **73.7°**, for the reason at the end of this section.

There is nothing left in the model that could supply the other forty. The hip has a dancer's extension in it. The
pelvis has a dancer's everything. The spine sits above the pelvis and cannot change the angle between two femurs
whatever it does. So the parts and the whole in the published literature do not add up, and the honest report is
that rather than a number chosen to make them. Either the ninety is not the angle between the femurs — it may well
be the leg's angle to the floor or to the trunk, which a forward-leaning dancer makes much larger than the angle at
the hip — or the parts were measured on movements that are not this one.

I had assumed for three rounds of this work that the missing degrees were at the hip, and that only the absence of
a published figure stopped me putting them there. The figure exists, and a professional dancer's hip extends five
degrees further than an untrained one. For the movement an arabesque is named for, a dancer's hip is barely better
than anybody's — which is of a piece with what this file already found about turnout, where the dancer's advantage
is below the hip and not in it.

### A measured figure that made the number go down

Adding a dancer's hip extension raised what the hip alone gives from 17.4° to 23.3°, as it should. It *lowered* the
whole arabesque, from 52.4° to 47.7°. That looks like a contradiction and is the non-commutativity of rotations for
the third time in this file: a larger sagittal extension at the hip does not add to a composition in which the
pelvis has already tipped and swung the leg out to the side. Three rotations are not three numbers, and that holds
for making things smaller as well as larger.

The same arithmetic settles what the pelvic turn is for. On its own it leaves the angle between the thighs
unchanged — to within three tenths of a degree, which is this library's fixed-point arithmetic and not the geometry
— while carrying the toe 101 mm further behind the body and 467 mm across it. The leg swings round at the same
height. That is what a dancer means by opening the hip in an arabesque: it changes where the leg points, not how
high it is, and the height has to come from the tilt and the obliquity.


### The order of the three turns

The forty degrees that seemed to be missing were partly there all along. The pelvis was turned about the body's long
axis first, then tipped, then hitched. Baker (2001) showed that a pelvis measured in a gait laboratory is described the
other way about, and that is how the dancers' figures were given. Built in that order, with the same measured
angles and nothing else changed, the arabesque reaches **73.7°** between the thighs. Twenty degrees of opening at the hip,
which no dancer in the study was asked about, would bring it to 91; Feipel and others measured 91 ± 9. The opening is
not added, because nobody measured it. The lower back now carries 95.8 N·m rather than 61.7.

### Standing up in it

The trunk in that arabesque lay flat out in front, with the bottom of the neck 50 cm before where it is in standing. The
reason was a sign. Feipel and others say the lower back leans to the *same side as the raised leg* and turns *away* from
it; this library had both the other way round. The pelvis goes down on the standing side and round with the leg, and
the back undoes some of each, which is what brings the chest up.

| | here | measured, 25 dancers |
|---|---|---|
| lower back arched, leaning, turned | 21°, 22°, 11° | 21 ± 10°, 22 ± 7°, 11 ± 6° (given to the pose) |
| bottom of the neck, forward of standing | 25 cm | 23 ± 4 cm (not given to it) |

The chest is asked for all its range the same three ways, since Hagins and others (2021) found its joints at or near their
end in 59 dancers. The neck is a choice: it turns the face to the front. The lower back now carries about 55 N·m rather
than 96. A leg carried out to the side had the same two signs wrong and is put right with it. The abstract does not say
whether the 23 cm is the neck or the ear, or how it lies to the camera, so it is a check on the whole and not a close one.

Nor did the body stand up. Its balance point was 19 cm behind the feet in a demi-plie, 14 to the side in a tendu, and in
fourth position both feet had been put in front. A slanting leg stood on the edge of its foot. `motion/balance` now settles a position for the body that takes it: the standing hip carries the foot under the
balance, the ankle lays the sole flat, and a foot pointed along the floor is lifted until it only touches. In all 54
positions, for a man and a woman, the balance is over the feet to 3 mm. What it takes is small, mostly under ten
degrees at the hip, which is why nobody notices doing it. It is a balance held still, with no sway in it.

### The arms

A lifted arm used to be lifted at the shoulder's ball alone, beside a collarbone and a shoulder blade that never moved, and
nothing could turn an arm about its own length. `skeleton/arm` does both.

**The shoulder.** Ludewig and others (2009) fixed pins in the bones of 12 people and recorded them as the arm went up. The
collarbone and the shoulder blade here go from their resting angles to their angles at the top, in step with the arm, and the
arm goes with the socket. Read back off the bones with the arm at 144 degrees, the blade points 50 degrees up, from 5, and the
ball has made the other hundred. What is left out is the difference between lifting in front and to the side, shrugging, and
anything the blade does with the arm behind.

**The arm itself.** The upper arm turns about its own length, the forearm turns the palm by rolling the radius round the ulna,
which stays still, the hand bends at the wrist, and the arm goes behind the body. The forearm's ranges were measured in 674
people; the others are the Academy's reference values. In life the ulna moves a little too, and here it does not.

The muscles were fixed to these bones before any of this could move, so what they do now is a check on where they are:

| | muscles found, with their leverage |
|---|---|
| turn the upper arm out | back of the deltoid 27 mm, infraspinatus 20, teres minor 17 |
| turn it in | chest 18 and 19, subscapularis 15, front of the deltoid 14 |
| turn the palm up | biceps 9 |
| carry the blade up with the arm | upper trapezius 22, serratus 18, lower trapezius 13 |
| bring it back | rhomboids 16, levator scapulae 18 |

Those are the ones the anatomy names. The two pronators and the supinator are not in this body yet, so turning the palm down
is left to muscles that only help.

**The ballet's arms** needed the turns more than the lift. An elbow bends one way, so two arms lifted and bent overhead made
a V with the hands apart, and they are now the oval the position is. In second the palms face forward, in allonge the floor.
The angles were found by asking for the shape, so they are a description of the position and not a measurement of a dancer.

### On pointe, and down to the floor

Fokine's dance of the swan is made of one step, the *pas de bourree suivi*: on pointe, in many tiny steps, while the body goes
along as if it were carried. `motion/glide` makes it from the top down. It is told only the way the balance point goes along
the floor and which way the dancer faces. Each foot comes down where the body will be half way through its time on the floor,
stays exactly there, and is carried on; the legs are whatever reaches. So going sideways, coming forward, turning and standing
on the spot are all one thing. The tips stay within 3 mm of their places, one is always down, and the body does not rise or fall.

No study was found that measured this step. How many there are in a second (7), how long a foot is down, how high it is lifted
and how far the knees are eased are **set by eye**, and the file says so at each.

`motion/kneel` ends the dance: down on to the left knee, and then on to the heel with the other leg out in front. What is on
the floor decides the joints. The front foot stays where it is while the back one goes from its ball to its toes to the
kneecap, then the knee stays and the front leg slides out; the balance is between the two the whole way. A knee that is sat
on folds further than one that is only bent: Zelle and others (2007) measured 156 degrees in ten people kneeling right down,
against 138 to 142 here for a young body, so `sat_on()` allows it that and nothing else does. Skin and muscle are left out,
so it is the kneecap itself that touches.

### The Dying Swan, whole

`motion/swan` is the dance those two were made for: the 53 movements Mikhail Fokine published in 1925, in his order, set to all
28 bars of Saint-Saens' *Le Cygne*. `the_swan()` works it out for a body and `at_(ms)` gives any moment of the 173.5 seconds.
Fokine says what is done and hardly ever how long it takes, where on the floor, or at what angle. Which bar each movement
starts in, the size of the floor pattern, the shapes of the arms and how fast the hands tremble are **ours, set by eye**, and
no dancer has judged them. The file says which is which.

What joins the parts is `motion/placed`. At every moment it is said where the balance point is, how high the body is carried and
where each foot is, and the legs are whatever does that. So a foot that is standing stays, and going from pointe down to the
knee and up on to one leg is one thing and not three. Checked fifty times a second through the whole dance: something
always holds the body up, no bone turns more than 9 degrees in that time, and the hips never move more than 20 mm.

The first version passed every one of those checks and was still wrong. Working out the push of the floor showed a body that
hung up to 32 cm outside its own feet on the way down to the knee, since the back foot was in the air. She now lunges: the
foot goes down behind, slides back on its toes as the weight comes between the two, and lies flat only when the knee has the
weight. Along the floor the feet follow the way she goes and the body follows that way averaged over what is coming and what
has been, which is how a weight on top of a pole must be carried, so she leans into a circle and leads into a run. The worst
is now 7 cm, for a moment, between one foot and the next.

And then it was jerky, which David saw at once and no test had asked about. Every joint came to rest at every one of seventy
shapes, all of them together. Now each joint has one line through all its shapes, which keeps its speed through any shape it is
only passing. The back leads by 0.11 s and the elbow and the hand come 0.11 and 0.19 s after the upper arm. The body's path is averaged
over a quarter of a second either side, so the floor's stages run into each other. The hands tremble three times a second and not five,
the feet are lifted 6 mm and not 12, which had bent the knees at every step, and a foot rolls on to its toes before it leaves.
Across the dance the fingers' acceleration (the level that 95 moments in 100 stay under) went from 16 to 5 m/s2. The beaten arms turn inwards going up and outwards
coming down: Kawano and Kuno-Mizumura (2022, doi 10.21091/mppa.2022.1006) found that turning to be part of what 34 people saw as
beautiful in 12 dancers. The times and amounts here are by eye, and no measurement of a real dancer's smoothness was found to set them by.

`motion/record` writes a movement down with no anatomy in it: 81 whole numbers a moment, saying which way each limb points and
which foot is on the floor. The same standing body at 1650 mm and at 1850 mm gives the same numbers to within a few degrees, so a figure on
a stage or a dance score can use it without knowing whose bones it came from. The ankle folds only 13 degrees here, so
the heel of the front foot lifts by several centimetres in the lunge, and the toes bend to stay down.

`anatomy working TURN LEAN W H S B BANDS swan MS` draws a moment of it, and `gliding N` and `kneeling N` draw its two halves.

## In the air

`motion/jump.cap` holds four jumps: a sauté in first, a changement, an échappé and a saut de chat. Once the feet leave the floor
nothing a dancer does can change where the balance point goes. So a jump is made the other way about from everything
else here: first where the balance point must be, then the pose, and last of all where that puts the pelvis. The speed at
leaving, the time in the air, the length of the push and how hard the floor is pushed all follow from how high it goes.

| | rise, mm | in the air, ms | push, ms | force on the floor, body weights |
|---|---|---|---|---|
| sauté in first | 188, measured (Vieiro Pérez and Romero-Arenas 2023) | 390 | 191 | 2.0 |
| changement | 188, borrowed from the sauté | 390 | 189 | 2.0 |
| échappé | 188, borrowed | 420 | 189 | 2.0, then 2.2 on landing |
| saut de chat | 150, from 0.35 s measured in the air (Perry and others 2019) | 367 | 270 | 1.6, then 2.1 |

The force is what an even push would need. A real push is not even, and its peak is higher. On the floor neither foot
slides, forward or to the side, by more than half a millimetre, and the balance point goes over it without a jerk. The
speed of the saut de chat, two metres a second, was set by eye. Whether a given body is strong enough is not asked.
`anatomy working TURN LEAN W H S B BANDS jumping "saut de chat"` shows five moments of one.

## Are the muscles staying in place?

Asked that, I measured rather than answered, and the answer was no.

A muscle was being carried along rigidly with whichever bone it happened to lie nearest. That is a thing a muscle
cannot do, because a muscle spans a joint and a rigid copy belongs to one bone. It was tolerable while the body was
posed only at its limbs, where a muscle's two ends mostly move together. The pelvis ended it: the pelvis turns
about the standing hip and leaves that leg where it is, so **every muscle crossing the standing hip has one end
moving and one end still**. Measured in a dancer's arabesque, the standing side's adductors, gracilis, pectineus
and obturators were being drawn up to **145 mm** from where their own attachments put them, against 37 mm when the
same leg is merely posed.

The machinery to do it properly already existed and only one view used it. `show_working` rebuilt the muscles along
their attachment lines; every other posed view carried them rigidly, including the one every picture in this
directory is made from. Now every posed view rebuilds them. This still did not ask whether the attachments were on the
bones, and they were not: see "Fixed to the bone, and staying there" above.

The test for it asserts the gap is **large**, not small — more than ten centimetres between the rigid copy and the
attachment-built muscle, on the standing side. If that assertion ever starts failing because the gap has closed,
something has stopped the pelvis moving rather than fixed anything.

### And my own picture was mislabelled

Re-rendering the plate above showed a cambré back standing upright with its arms down. Adding the grand battement
derrière to the repertoire had moved every position after it down by one, and the script that renders the plate had
the old numbers written into it, so twelve positions were drawn under eleven wrong labels. Nothing in the library
was wrong; the caption was.

The library's own tests had never been exposed to this, because they look positions up by name and assert the name
was found — a lesson this file recorded earlier, after renames made several tests pass vacuously. The program did
not offer that, so it does now: `holding` takes a position's name as well as its number, and a name either matches
or it does not.


## Standing on the floor

The body here is rooted at the pelvis: every joint turns about the one above it, and nothing holds the whole of it
up. So a pose that points the foot hard enough simply puts the toe through the floor. Across the danced phrase the
lowest foot reached **82 mm below** the floor it started on, which in a figure 1750 mm tall is the difference
between a dancer and a dancer sinking.

`floor_lift` says how far a posed body must be raised to stand on the floor again, and every posed view applies it.
The library's own places are left rooted at the pelvis — this is the drawing's business, because a picture of a
dancer standing 82 mm into the floor is wrong in a way a table of joint angles is not.

Only the feet are weighed. Grounding on the lowest part of the whole body would lift it whenever a hand dipped
below the ankles, which is exactly what a cambré forward does on purpose, and a dancer's fingers do not hold them
up. The feet are picked out by where they rest rather than by a list of names: anything whose middle sits below the
ankle joint in the unposed body is foot, which is a fact of the skeleton and so cannot fall out of step with it.

A body in the air is not lifted by this. `motion/jump` places it by its balance point instead.

### A bound that was quietly too small

Rendering the plate again then produced three blank frames and no error. The program takes a position by name now,
and its limit on the length of a command-line argument was 40 bytes' worth of nothing in particular — ample for the
numbers it was written for, and silently too small for "developpe a la seconde". The three longest positions in the
repertoire were refused, and a script asking for twelve of them got nine pictures and three empty files.

A bound that silently truncates the work is worse than one that is too large. It is now checked against the longest
name the repertoire actually holds — "yee jee kim yeung ma (the stance)", at 33 characters — rather than guessed.


## Sources

- Breathing: the alveolar ventilation equation and round textbook stores and drives. Sugar: R. Bergman and others' minimal model (1979). Warmth: the two-node model of A. P. Gagge and others (1971), with 5.28 W/K through the flesh and 1.163 W/K for each litre an hour of skin blood.
- Joints: J. M. Soucie and others, *Haemophilia* 17 (2011) 500, a CDC study; the means as tabulated in *Sensors* 19 (2019) 2629, Table 3.
- Where the muscles are fixed: Texas Tech University Health Sciences Center, *Anatomy Tables: Muscles*,
  <https://anatomy.ttuhscep.edu/anatomytables/muscles_alpha.html>. What leverage they have: W. Murray and others (1995),
  doi 10.1016/0021-9290(94)00114-j; H. Ruckstuhl and others (2009), doi 10.1016/j.jse.2008.10.021; J. Otis and others (1994),
  doi 10.2106/00004623-199405000-00007; G. Nemeth and H. Ohlsen (1985), doi 10.1016/0021-9290(85)90005-3; K. Vaarbakken and
  others (2015), doi 10.1016/j.clinbiomech.2015.02.004. All but the first found through PubMed.
- The jaw: V. Ferrario and others (2005), doi 10.1016/j.archoralbio.2004.10.002.
- The walk: L. Lau and others (2020), doi 10.2147/CIA.S270407; R. Bohannon and A. Andrews (2011),
  doi 10.1016/j.physio.2010.12.004; M. Orendurff and others (2004), doi 10.1682/jrrd.2003.10.0150.
- The knee sat on: J. Zelle and others (2007), doi 10.1016/j.clinbiomech.2007.03.009.
- The shoulder: P. Ludewig and others (2009), *Motion of the shoulder complex during multiplanar humeral elevation*, doi 10.2106/JBJS.G.01483.
- The pelvis's order of turns: R. Baker (2001), doi 10.1016/s0966-6362(00)00083-7. The arabesque: V. Feipel and others (2003),
  an abstract of the International Society of Biomechanics; M. Hagins and others (2021), doi 10.1016/j.gaitpost.2021.05.032.
- Jumps: S. Vieiro Perez and S. Romero-Arenas (2023), doi 10.12800/ccd.v18i56.1811; M. Perry and others (2019),
  doi 10.2147/OAJSM.S234289.
- Circulation: the ventricle's stiffening is from the model of Simaan and others as given in arXiv:2403.00177, equation 15; oxygen on haemoglobin from J. Severinghaus (1979).
- Haemoglobin: S. Prahl, <https://omlc.org/spectra/hemoglobin/summary.html>. Bilirubin: <https://omlc.org/classroom/ece532/class3/bilirubin.html>.
- Scattering: S. L. Jacques, *Phys. Med. Biol.* 58 (2013) R37, Table 2.
- Melanin and bloodless tissue: *J. Biomed. Opt.* 25 (2020) 085003, Table 1.
- Long bones and stature: M. Trotter and G. C. Gleser, *Estimation of stature from long bones of American Whites and
  Negroes*, *Am. J. Phys. Anthropol.* 10 (1952) 463, table 13. The tibia protocol: R. L. Jantz, D. R. Hunt and L. Meadows,
  *Am. J. Phys. Anthropol.* 97 (1995) 1.
- The direction of the sex difference in limb proportion, checked at matched stature against something that is not a
  regression: ANSUR II, C. C. Gordon and others, *2012 Anthropometric Survey of U.S. Army Personnel*, NATICK/TR-15/007,
  4082 men and 1986 women (the medians used here are the published summary statistics for stature and trochanterion
  height); and K. Kato, T. Yajima, M. Kouchi and H. Hoshi, *Sex Difference in Somatometry Viewed from a Comparison of
  Similarly Tall Men and Women*, *J. Anthropol. Soc. Nippon* 97 (1989) 81, which matched men and women over 170 to
  179 cm.
- The skin record's thresholds: V. Terushkin and others, *Changes observed in slow-growing melanomas during long-term
  dermoscopic monitoring*, *Br J Dermatol* 166 (2012) 1213 (doi:10.1111/j.1365-2133.2012.10846.x); G. Babino and
  others, *Melanoma diagnosed on digital dermoscopy monitoring*, *J Am Acad Dermatol* 84 (2021) 1568
  (doi:10.1016/j.jaad.2020.07.013). Both read as abstracts only.
- The hip's extension in dancers: K. Zaback, *Hip flexor extensibility and its correlation to arabesque height and
  lower back pain in advanced dancers*, University of Montana undergraduate theses, 17 dancers measured prone. Read
  as the reported means, not in full.
- The pelvis in dancers: S. Bronner and S. Ojofeitimi, *Pelvis and hip three-dimensional kinematics in grand
  battement movements*, *J Dance Med Sci* 15 (2011) 23 (doi:10.1177/1089313X1101500103). Read as the abstract and
  the reported peak angular displacements, not in full.
- The upper limb's daily tasks: Kawai and others, *Functional range of motion for basic seated activities of daily
  living tasks*, *Front Sports Act Living* (2025) (doi:10.3389/fspor.2025.1646326). Read as the abstract and results
  tables, not in full.
- The lower limb's daily tasks: W. Laubenthal, G. Smidt and D. Kettelkamp, *A quantitative analysis of knee motion
  during activities of daily living*, *Phys Ther* 52 (1972) 34; P. Rowe and others, *Knee joint kinematics in gait
  and other functional activities*, *Gait Posture* 12 (2000) 143. Both read as abstracts only.
- Methods are credited at the head of each file that uses them.
