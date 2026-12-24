# Keel face library

**Status:** research prototype. Not medical, and not a tool for judging what a real person feels.

A grown human face that feels, drawn wholly in Capstan: no shader, graphics card, imported mesh, photograph or third-party code.

![An invented man, smiling](happiness.jpg)

![At rest, happiness, sadness, anger; fear, surprise, disgust, contempt](feelings.jpg)

*Top: at rest, happiness, sadness, anger. Bottom: fear, surprise, disgust, contempt. One head throughout; only the muscles differ.*

![Another invented person, beginning to smile](another.jpg)

*The same sculpture with other numbers: skin, eyes, hair, nose, lips and jaw.*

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
| `lib/muscle` | The muscles, the feelings, and where a point of flesh goes |
| `lib/face`, `lib/mouth` | The head; teeth, gums, tongue, eyes, shirt |
| `lib/skin` | Blood, pigment, oil and pores over the face; lips; the white of the eye |
| `lib/tress`, `lib/hairs` | Hairs, and where they grow |
| `lib/light` | Light followed through skin, hair and eye |
| `lib/film` | The lens, the grain cleared, and the picture |
| `lib/sitting`, `lib/view` | The studio and the camera |

From [Keel's medical library](../keel-medical/README.md) it uses, unchanged, the arithmetic, the tissues and their optics, a few helpers for shapes, and the rule on age. It uses nothing from the game.

## Build and draw

After `make native`, from this folder:

```sh
python3 build.py portrait                                 # through the C back end, which is quicker to run
python3 build.py portrait --native                        # with no C at all: the same picture, to the byte
python3 draw.py out.png 0 0 1 100 0 720 796 24 100        # who, from, into, how far, view, width, height, samples, clean
python3 pictures.py                                       # every picture here, and a film: an hour or so on two processors
python3 tests/check.py
```

Feelings are numbered from 0, at rest, in the order of `lib/muscle`. `programs/look` draws bare clay in seconds, for judging shape.

## Rules

Keel's Acceptable Use Policy binds this library (`research/keel-k7/ACCEPTABLE-USE.md`; the project-wide text is #1221). Everybody is grown and clothed. No real person's photograph, scan or likeness may be put here. `tests/check.py` keeps a list of the pictures allowed, and a test checks that no skin shows below the neck of the shirt.

## Known limits

- **Good, not yet photographic.** The hair is the weakest part: one short cut, too even at the crown. There is no down on the cheeks and no wet line along the lids.
- **The folds are drawn where anatomy puts them, not grown.** Skin does not slide, bunch or resist, and pores do not stretch with it.
- **By eye:** how far each muscle carries the flesh, how strong each is in a feeling, all proportions, where blood and oil lie, and the hair. Nobody trained in the Coding System has checked the feelings, and nobody clinical has checked anything.
- **Dark skin is corrected by eye.** The published pigment figures alone came out too orange, so part of what the pigment takes is taken evenly from all three colours. This is not in the medical library.
- **One head in two versions.** Both people share a build. A wider range needs more numbers than there are now.
- **Slow.** Minutes to a picture on two processors.
- **People differ in how they show a feeling, and cultures do too.** These patterns are conventional ones for drawing with. They are not evidence of what anybody feels.

## Sources

- Muscles and feelings: P. Ekman and W. Friesen, *Facial Action Coding System* (1978); with J. Hager (2002).
- Methods are credited at the head of each file that uses them.
