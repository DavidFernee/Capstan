# Keel visage: the one head that Keel's game people share

A grown face from its bones out: skull and jaw, flesh, lids, lips, two ears of its own, the muscles that move it and what years do to it.
Taken from Keel's face library (#1289), which says where its measures come from and which are by eye, and renamed so that it can stand
beside the game's files. #1289 is built on the medical library; this is not.

**It has no neck.** `sculpted` stops under the jaw. The body it is put on brings the only neck there is. Faces used to be copied in with a
still neck of their own, which each body had to sort out and throw away, and what it missed thickened necks and dragged shoulders.
`bust` is the same head with a plain neck, for a portrait of a head by itself.

```java
Looks_ a=anybody(4711);                                                     // every number is somebody invented, always the same one
Looks_ b=somebody(12).from(SOUTH_ASIA).woman().aged(34).jaw(POINTED_JAW).done();
Face_ h=new Face_{who:b,p:in_manner(feeling(HAPPY,60),b.manner),skin:putty(PUTTY_SKIN)};
Putty head=sculpted(h);                                                     // clay_far(...) says how far a place is from its skin
```

| File | What it does |
|---|---|
| `lib/putty` | Lumps pressed together, hollows cut out, strokes of a brush. A lump too far off to matter is passed over |
| `lib/ear` | Ears nobody else has, twenty-two numbers to each |
| `lib/visage` | What somebody looks like (`Looks_`), the muscles, and the sculpture |
| `lib/feeling` | The pattern each feeling makes, and how much of it somebody shows |
| `lib/folk` | The easy way to people, and how far invented people differ from each other |
| `lib/crowd` | Measures a face from its skin, so that a crowd can be set against a survey |

## How different people are

![The same six people before, above, and now, below](images/faces-before-after.jpg)

Skin alone (no homeland named) picks a homeland where that skin is common. Then every bone, feature and ear is drawn separately. 100 men and 100 women, measured from
their skin, against 3,997 people at work in the United States (Z. Zhuang and B. Bradtmiller, 2005, table VI,
[NIOSH](https://stacks.cdc.gov/view/cdc/190020/cdc_190020_DS1.pdf)). Average and standard deviation, mm:

| Breadth | Men here | Men surveyed | Women here | Women surveyed |
|---|---|---|---|---|
| Cheekbones | 146.0, 7.4 | 143.5, 6.9 | 136.4, 5.9 | 135.1, 6.5 |
| Jaw | 118.6, 10.3 | 120.4, 10.4 | 106.6, 7.3 | 110.1, 8.9 |
| Nose | 37.9, 3.9 | 36.6, 4.1 | 34.4, 4.4 | 33.2, 3.9 |
| Mouth | 50.4, 4.7 | 51.1, 4.2 | 47.2, 3.3 | 48.0, 4.0 |

`research/keel-athletes/programs/crowd.cap` prints the measures, and `programs/checks.cap` there requires a smaller crowd to stay close to the survey. Only breadths are
checked there. Those are this library's own heads. Finished people have a finer face of their own, whose heights, eyes and skull are checked too:
[Held to surveys](../keel-athletes/README.md#held-to-surveys).

It needs three things from whoever uses it: `dice(seed,k)`, `Years` and `years_old`. `sources.sh` lists the files.

## Changed here since #1289

- **Temples and brows.** The temple is filled and the forehead turns its corner slowly. There was a shelf from eye to ear and a box round the brows.
- **Mouth.** The lips lie on a broad base, not a narrow one that made them pout.
- **Eyes.** The upper lid lies a little over the iris. One that clears it stares.
- **Nose.** The wings melt into the tip, and the nostrils face down.
- **Short strokes fade.** A cleft chin and the hollow under the lip were slots with square ends.

These were judged by eye, on heads in clay and in photographs. #1289's own measured tests have **not** been run on this copy.

## Rules

Everybody is an adult: an age under eighteen cannot be written down. Nobody is real: there is no way in for a photograph here. The names of
places move a few averages for invented people, and must not be used to tell where a real person is from.

## Brows, eyes and foreheads

Until 25 December 2026 every face had the look of a Neanderthal. Measured, the brow stood 18 to 19 mm in front of the eye on a man; it should be [8 to 10](https://pocketdentistry.com/forehead-eyebrows-and-eyes/). The point between the brows was level with the base of the nose; it should be [10 mm behind it, give or take 3.5](https://patents.google.com/patent/US5951498). The brow, forehead and root of the nose have gone back, so that six people measured have brows 7 to 11 mm in front of the eye and that point 4 to 8 mm behind. Eyes are 1 mm further forward and a little longer, pupils are the size they are in daylight, and a man's hairline is 5 mm higher; those are by eye.

![Before above, after below](images/brow-before-after.jpg)
