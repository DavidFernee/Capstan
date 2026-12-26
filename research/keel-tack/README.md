# Keel tack

**Status:** research prototype, stacked on #1230. Not a supported contract.

A light horseman's saddle, bridle and marching order of 1917, fitted to any of #1230's horses. All Capstan, and nothing of #1230's is changed.

![The saddle on Major, a Waler](images/saddle.jpg)

## Use it

```
Portrait p=bodied(horse,bones,11,420,root);
Back k=tacked(p,horse,bones,bones,root,marching_order());      // or riding_only()
Perch seat=perch(k);                                           // where a rider sits, and what the feet and hands are in
```

`programs/saddled.cap WHO MS MMS VIEW LIGHT WIDE KIT` draws one of the troop: `saddled 0 4000 0 8 1 1100 1` is the picture above.

![Smoky grazing](images/grazing.jpg)

## How it fits

The horse is measured first: its back is felt from withers to loin, and from the spine round to the belly. Everything is then cut in its own true size and placed by how far along the back and how far down the side it lies. So one saddle sits on any horse, and goes with the back when that tips at the gallop. The bridle is laid on the head the same way, and turns with it.

![At the gallop](images/gallop.jpg)

## A trooper mounts

![Standing to his horse, foot in the iron, heels together, leg over, and in the saddle](images/mounting.jpg)

He mounts, sits at attention and dismounts by the drill of the Light Horse. The irons turn to his feet, and the reins go to his left hand. He and his clothes are worked out by `research/keel-cloth` (#1225) and handed over in a file, because #1219's people and #1230's horses use some of the same names and cannot be one program:

```
perch 0 1                              # here: where the seat, irons, arches and neck are   -> perch.csv
mounts 126 0 1360 5 0                  # keel-cloth: an Australian light horseman, every twentieth of a second   -> figure-0000.csv ...
mounted 0 0 1360 5 0 1 960 1           # here: him on the horse   -> mounted-0000.png ...
```

All three run in the same folder. `lib/rider.cap` checks every number of a figure file, and refuses one that is cut short.

**Nothing of a rider is ever inside the horse.** Three things see to it, in this order:

1. **The horse is solid to his legs.** `programs/perch.cap` writes the outline of the horse with its saddle and all that is strapped to it, and `research/keel-cloth` pushes thigh, shin and boot out of that outline at every moment of the drill. A leg that cannot be got out stops the program there.
2. **His legs are looked at again here,** against the horse's own flesh and kit, before anything is moved. If one is more than 6 mm further in than soft flesh gives, `mounted` stops: it does not draw it, and it does not move the leg to hide it. An earlier version did move it, by as much as 182 mm, and so passed a film in which his right leg went through the horse.
3. **His clothes** are then laid on the surface: a corner that would be inside is brought out, and a triangle that would still cut the corner is cut finer. Every corner, edge and face is looked at once more, and anything still inside is not drawn.

In the film of the whole drill, 273 frames, none was refused.

**One wind.** The gust on his tunic at each moment also blows the mane and tail, bends the grass and carries a little dust along the ground. The horse's hair settles to each gust as #1230 has it; it has no swing of its own.

## Wear

`lib/leather.cap` puts years of use into every piece of leather. The dye lies unevenly. Knees, seat bones and hands darken it with grease; cut edges lose their dye; it creases where it bends, crazes where it is dry, and carries scuffs and dust. `aged(...)` gives the colour and the height of any place, and `worn_piece` says where a piece is rubbed. The flaps and wallets are sewn. How strong each of these is was set by eye.

## How it is known

| What | From |
|---|---|
| Steel arches, beech side bars, leather and felt panels, V attachment, sweat flap, split girth with two buckles, two-bar irons, surcingle | Australian War Memorial REL22201.001 and REL30045.004 |
| 61 cm long, 36 wide | Bendigo Military Museum 2013, on Victorian Collections |
| Blanket two inches past the bars; arch two fingers clear of the withers; girth four inches behind the elbow; surcingle over the girth; how each strap of the bridle lies | Australian Light Horse Association, *Harness and Saddlery*, chapter 5 |
| How to mount and dismount | The same association's drill, sections 75 to 77 |
| What is carried, and on which side | The same association's Standing Orders for Dress and Equipment |

**By eye:** the curve of the arches and seat, the outline of the flaps, the shape of the bags, every thickness, how far the irons hang below the seat (690 mm), and all colours and wear.

![The bridle](images/bridle.jpg)

## Checked

`programs/tack_checks.cap`, fourteen checks:

| Check | Result |
|---|---|
| Twelve Walers: the girth behind the elbow | 101 to 104 mm; four inches is 102 |
| Saddle and what hangs on it more than 3 mm inside a horse | 0 of 1,732,344 corners |
| Bridle and rope, the same | Under 1%, below the jaw |
| Six strides at the gallop: how far the seat moves on the back | 1 mm |
| Leather: rubbed by a knee, along a worn edge, under dust | Darker, paler, paler |
| A rider's figure cut short at any place | Refused |
| Balls, planks and sheets pushed into twelve horses at 80 places | 61 came right out, 19 were refused, none would be drawn inside |
| 192 riders with a leg through a horse, 96 with their legs over or beside one | All 192 caught and none drawn; none of the 96 refused |
| Side bars and seat | 607 by 375 mm |
| Thoroughbred, Clydesdale, Shetland and a two-year-old | It lies on them too |

The front arch stands a set height above the withers, so its 51 mm of clearance is a choice and not a finding.

## Known limits

- **It is not under load.** Nothing gives when somebody sits in it, and leather neither stretches nor creaks. Stirrups turn to a foot but do not swing, and the horse does not feel a rider get on.
- **One size.** The real saddle came in three. It lies on a Shetland, but is far too big for one.
- **The irons and bridle are left out of the check**, because a rider's feet and hands are in them, and so are the horse's mane and tail. The horse's outline there is its flesh, not each hair.
- No rifle, sword, water bucket or picket peg. No maker's mark, on purpose.
- The buckles are frames and tongues only, and the V straps are mostly hidden by the flap.
- Straps do not press the coat or mane flat, so hair may lie over or through them.
- When a horse rests a hind leg its hip drops, and the back of the blanket does not follow.
- No saddler or horseman has looked at it. The repository's full suite was not run.
