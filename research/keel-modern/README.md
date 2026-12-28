# Keel modern

Contemporary clothes for Keel's people: a shirt that buttons down the front, a polo, a sailing jacket, and a library of outfits that Keel's crowds are dressed from. Research, written in Capstan.

David asked, on 26 December 2026, to see shirts worn open "with all different button combinations", and sailing jackets that take the rain as cloth would, and "some more interesting outfits" for the crowds: "you can start the modern fashion library. And that's where all of the outfits will come from."

## What is here

| File | What it does |
| --- | --- |
| `lib/hanging.cap` | Cloth in several layers that hangs on somebody: bands and collars stiffer than the rest, one front lying over the other, buttons, rain soaked up |
| `lib/shirt.cap` | The cut of a shirt, a polo and a sailing jacket to anybody of `research/keel-athletes`, and which buttons are done up |
| `lib/cottons.cap` | What poplin, chambray, oxford, a coated shell, a button and a drop of water look like, dry and wet |
| `lib/positions.cap` | Seven positions that crease a shirt, and four of dance and yoga |
| `lib/drops.cap` | Drops standing on a coated shell |
| `lib/fewer.cap` | The same hung cloth, or any surface, in far fewer corners, for a game or a phone |
| `lib/wardrobe.cap` | Patterns, made to measure: tops, trousers and shorts, skirts, dresses, scarves, beanies |
| `lib/fabrics.cap` | What jersey, knitting, fleece, denim, cord, flannel, prints, quilting, wool and drill look like |
| `lib/shirt_cut.cap`, `lib/cloth_numbers.cap` | A shirt's cut in numbers, and which cloth is which: all a program needs to name a garment |
| `lib/outfit.cap` | Who wears what: a whole outfit from a number, an age and the weather, as a list of plain garments |
| `lib/dressing.cap` | Puts any such list on anybody |
| `lib/packed.cap` | An outfit in few corners, each sharing the movement of up to four bones, written to a file. Its corners are taken away by `lib/ease.cap` in keel-athletes, which tears no cloth and keeps the edges of stripes |
| `lib/beneath.cap` | Which skin a garment hides, so that it can be left out and never come through as somebody moves. Needs nothing else here |
| `lib/unpacked.cap` | Reads that file. Needs nothing else here, so a stadium's program can use it |
| `lib/slides.cap` | Lets the sleeves of an outfit read back slide on the arms, so that the cloth beneath a raised arm is no longer drawn out: works out anew which bones carry each corner, and where it lies at rest |
| `programs/photo.cap` | Photographs of somebody in a shirt or jacket, once for each way of doing it up |
| `programs/checks.cap` | Hangs one and measures it |
| `programs/hang.cap` | A quick look at the cloth on a plain clay figure, to work by; a woman's is drawn without the figure |
| `programs/polo_seen.cap` | A polo on somebody, in any fit and any of the positions, photographed all round and close to, to be held beside photographs of real ones |
| `programs/handed.cap` | Jackets and polos for Enterprize's crew, written down for the ship's own program: `handed WHO CORNERS OPEN RAIN > jacket0.csv` |
| `programs/rack.cap` | Outfits as they hang on somebody, with nobody drawn in them |
| `programs/worn.cap` | Somebody in one of them |
| `programs/packed.cap` | Writes an outfit down for a crowd, cut to the body and head of the one who wears it; an outfit of another number can be cut for the same person |
| `programs/seated.cap` | Checks a written outfit in eight of the crowd's own positions |
| `programs/slid.cap` | Writes one down again with its sleeves let slide: `slid NUMBER WOMAN FILE > new.kwn`, about a minute |

The people, their hair, their jeans and the camera are those of `research/keel-athletes`, used as they are, so an improvement there arrives here by itself.
One line is added to its `kit_look` as it is read (`sources.sh`), which sends cloths numbered 40 to 99 to `lib/cottons.cap`.

## How an open shirt comes about

Nothing in the program says how wide a shirt opens. Seven buttons are seven threads between the two fronts, and each may be there or not, so all 128 combinations can
be asked for. Where buttons are missing a hand draws the fronts apart for three tenths of a second and lets go. The cloth's weight, the slope of the shoulders, the chest, friction, and the
stiffness of the bands and collar do the rest.

How far apart the fronts of a dry shirt stand, mm, at the top button and 100, 200, 300 and 500 mm below it (`programs/checks.cap`):

| Buttons done up | Man | Woman |
| --- | --- | --- |
| All seven | 22, 9, 5, 5, 13 | 17, 8, 5, 5, 16 |
| All but the first | 37, 10, 5, 5, 13 | |
| All but the first two | 81, 33, 10, 5, 13 | |
| All but the first three | 122, 123, 25, 5, 12 | |
| All but the first four | 130, 186, 116, 13, 10 | 93, 73, 35, 6, 14 |
| None | 140, 231, 251, 233, 229 | 110, 131, 149, 178, 222 |
| Only the fourth | 118, 124, 29, 18, 28 | |
| Second, fourth and sixth | 37, 13, 11, 15, 24 | |

After a minute of heavy rain the man's shirt weighs 1.76 times as much as dry and the woman's 1.82 times, and with the first three undone the man's fronts stand 110, 121, 22, 5 and 13 mm apart. These come from the
model and have not been compared with a real shirt.

## The polo

`polo_shirt(man)` is a knitted shirt pulled on over the head: short ribbed sleeves, three buttons 46 mm apart in a placket 150 mm long, and a collar knitted in one straight strip, whose ends hang down along the opening. In cloth `PIQUE` it is plain, has
a line round the collar and sleeves, has broad stripes, or has a collar of another colour. `pulled_on_with(undone)` says how many buttons are undone. David, 26 December 2026: "I don't know anybody who does all of the buttons up all of the way on the Polo", and, of
Enterprize's crew, "They'll all have the top button undone. Some will have two undone." So `outfit` undoes the first or the first two for everybody who wears one, and `programs/chosen.cap` requires it.

The front is cut only as far as the placket's foot, where the bands are sewn down, so the body below it is one piece. The body hangs straight from the chest, with room round it, and the ribbing at the end of a sleeve is knitted narrower than the sleeve
and draws it in. A thick knit folds broadly: threads 40 mm long keep it from folding smaller, and ripples as fine as the net it is reckoned on are smoothed out of it at the end. Whoever wears it standing first turns a little each way, arms low, and the cloth keeps some of the folds that makes; without that it hung like a board, however soft it was made. The collar and the opening are put straight again after. In a still picture whatever of the trousers a shirt worn outside covers is left out (`below_what_hangs`), so a waistband cannot come through where the cloth dips behind its edge; the ready people (`lib/packed.cap`) move, so they keep it and it can still show there. A button lies on the highest of what is about it. The proportions were set beside photographs of real ones and a
wholesaler's published size chart. The hem is open 48 mm at each side and hangs 18 mm lower behind. A collar that is turned down is kept 3 mm clear of the shirt, so its line is not lost where the shoulders bunch up.

| to have it | say |
| --- | --- |
| closer, or roomier and longer | `polo().fit(Fit.Slim)`, `polo().fit(Fit.Relaxed)`; a plain `polo()` is regular |
| with long sleeves, ribbed at the wrist | `polo().long_sleeves()` |
| with its collar turned up | `polo().collar_up()` |
| tucked into the trousers | `polo().tucked()` |

A woman's is cut shorter in the sleeve and taken in at the waist, and which cut is used goes by who wears it. Round the chest there are about 7 cm between slim and regular and 10 between regular and relaxed: those steps, and the vents, are set by us.
Tucked in, 28 mm is left above the belt to fall over it. `lib/positions.cap` has seven positions that crease a shirt: standing, arms up, arms folded, bending, twisting, sitting and hauling a rope; and for dance and yoga a foot stretched to the side with the arms curved overhead, a wide lunge, a leg lifted behind, and folded right over bent knees. With the arms straight up, the cloth on the shoulders stands up
in a thicker roll beside the neck than a real one does. Not made: the tape inside the collar, and stitching along the vents.

Trousers and skirts are drawn without the 45 mm at the waist, and under a polo or a shirt done up a man's vest is left out (a woman keeps a bra's worth of top): both are always covered, and both came through as lines.

## Outfits

`outfit(n,woman,age,warmth)` always gives the same clothes for the same four. The number picks one of sixteen sets of colours that go together, then what is worn next the skin, below, over it, and round
the neck and on the head. `warmth` runs from 0, a cold wet night, to 1000, a hot day. About one in three comes in a team's colours, which the crowd gives; the teams are invented.
An outfit is a list of `PlainGarment`s from `research/keel-wardrobe`, and nothing else is worn. `lib/dressing.cap` asks each garment for its cut, cloth and colours and knows none of them itself, so a garment improved in the wardrobe is improved on everybody, and no program that dresses people has to change. A uniform or a team's kit is a list of your own:

    List<PlainGarment> kit=new List<PlainGarment>();
    kit.push(polo().coloured(0x203A5C,0xFFFFFF,0xFFFFFF).undone(1));kit.push(shorts().coloured(0xE8E4DA,0,0));
    dress(a,outfit_of(kit),p);

`outfit_of` takes them in any order, and adds close shorts and a close top wherever the list leaves somebody without. A suit is such a list too: `suit_jacket()`, `double_breasted_jacket()` or `evening_jacket()` with
`shirt().undone(1)` and `suit_trousers()` in the jacket's colour: pressed wool, with a crease down the front and the back of each leg. On somebody who walks or sits the skirt of the jacket swings out
from the hips over the thighs, evenly and in one piece; below its button none of the shirt is drawn but the sleeves (`shown_above`). Shoes with a suit are black. Where a list has more than one thing that opens, the closest cut goes on first, tucked in, and each looser one is let out over it. What the outer one hides is then left out (`shown_past`, in
keel-wardrobe `lib/hose.cap`): each corner of the shirt looks all round for a way out past the jacket, and without one it cannot be seen, so it cannot poke through either. The shirt stays at the neck, down the front and at the cuffs. `stands_in(camera,a,o,p)`, in
`lib/stands_in.cap`, puts somebody and the whole outfit in front of a camera; `programs/suit_seen.cap` photographs suits, standing, sitting or walking. The jackets themselves come from the ships' crews (`lib/tailored.cap` and `lib/suits.cap` in keel-wardrobe).

How often anybody wears anything is supposed, not measured. A top and trousers that are both near the colour of skin (`like_skin`, a broad range set by eye) are never worn together: from far off they looked like nothing at all.

For a crowd, an outfit is made once to somebody's own measurements and written down in few corners: `packed` is told how many triangles' worth to aim for, and takes corners away where they are least missed. Told 1,000,000 it takes none, for a program that is to draw somebody from near (35 to 70 MB). The crowd's program moves it with the same bones as the body beneath, so
it costs no cloth simulation there. That is also its limit: the cloth does not swing or settle again when somebody sits, and it is drawn out into sharp folds below the arms when they are raised. `slid`, run afterwards on the file, takes most of that away: the cloth settles in each of the crowd's positions by itself, no thread longer than it was cut, and the bones
and shares that come nearest to all of those at once are written down in place of the old. An open coat still shows a little skin below a raised arm.

### Shoes

Sneakers are made in `research/keel-sneakers` (#1410), not here, and are part of the same wardrobe: Court high, Court low, Daily runner, Canvas plimsoll, Canvas high, Suede cupsole, Baseline, Chunky, Slip on
and Gum trainer. Dress somebody from here first, set the pose, then call `puts_on(athlete, sneaker(COURT_HIGH), floor)` before `enter`. Until the two branches are joined, outfits come with the plain shoes of `research/keel-athletes`.

## Rain

A coated shell takes up next to nothing. Drops stand on it, and on steep places the bigger ones are drawn out as they run. Cotton soaks: each place takes the rain that falls on it by how squarely it faces up,
what it cannot hold runs down the threads, and it creeps sideways into dry cloth. Wet cloth here is heavier, limper, darker and shinier, and is drawn on to skin it comes near.
How much each cloth can hold and sheds is in `research/keel-cloth/lib/fabric.cap`; this library only adds how it looks and hangs.

Not measured, and set by eye: how strongly wet cloth clings, how much darker it gets, how far a drop is drawn out. Cloth is always drawn opaque, wet or dry.
Its extra weight is reported but does not yet pull harder on the seams. Drops do not move from one picture to the next.

## Limits

- Everybody is an invented adult. Women always wear a bra or bikini top under an open shirt; `photo.cap` puts it on and has no way to leave it off.
- The designs are our own, after the general cut of such clothes. No maker's pattern, name or logo.
- The shirt tail flares a little below the last button. Under 1 thread in 1000 of a shirt, and about 1 in 700 of a jacket, is stretched by a quarter or more.
- One pose, standing. Nobody walks in these yet.

## To run

`research/keel-modern/check.sh`, after `make`. It takes several minutes.
