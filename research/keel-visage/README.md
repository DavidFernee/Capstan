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
| `lib/folk` | The easy way to people, whose sizes follow a survey of 3,997 |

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
