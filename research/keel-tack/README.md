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

## Wear

`lib/leather.cap` puts years of use into every piece of leather. The dye lies unevenly. Knees, seat bones and hands darken it with grease; cut edges lose their dye; it creases where it bends, crazes where it is dry, and carries scuffs and dust. `aged(...)` gives the colour and the height of any place, and `worn_piece` says where a piece is rubbed. The flaps and wallets are sewn. How strong each of these is was set by eye.

## How it is known

| What | From |
|---|---|
| Steel arches, beech side bars, leather and felt panels, V attachment, sweat flap, split girth with two buckles, two-bar irons, surcingle | Australian War Memorial REL22201.001 and REL30045.004 |
| 61 cm long, 36 wide | Bendigo Military Museum 2013, on Victorian Collections |
| Blanket two inches past the bars; arch two fingers clear of the withers; girth four inches behind the elbow; surcingle over the girth; how each strap of the bridle lies | Australian Light Horse Association, *Harness and Saddlery*, chapter 5 |
| What is carried, and on which side | The same association's Standing Orders for Dress and Equipment |

**By eye:** the curve of the arches and seat, the outline of the flaps, the shape of the bags, every thickness, how far the irons hang below the seat (735 mm), and all colours and wear.

![The bridle](images/bridle.jpg)

## Checked

`programs/tack_checks.cap`, eleven checks:

| Check | Result |
|---|---|
| Twelve Walers: the girth behind the elbow | 101 to 104 mm; four inches is 102 |
| Saddle and what hangs on it more than 3 mm inside a horse | 0 of 1,735,592 corners |
| Bridle and rope, the same | Under 1%, below the jaw |
| Six strides at the gallop: how far the seat moves on the back | 1 mm |
| Leather: rubbed by a knee, along a worn edge, under dust | Darker, paler, paler |
| Side bars and seat | 607 by 375 mm |
| Thoroughbred, Clydesdale, Shetland and a two-year-old | It lies on them too |

The front arch stands a set height above the withers, so its 51 mm of clearance is a choice and not a finding.

## Known limits

- **It is not under load.** Nothing gives when somebody sits in it, and leather neither stretches nor creaks. Stirrups do not swing.
- **One size.** The real saddle came in three. It lies on a Shetland, but is far too big for one.
- No rifle, sword, water bucket or picket peg. No maker's mark, on purpose.
- The buckles are frames and tongues only, and the V straps are mostly hidden by the flap.
- Straps do not press the coat or mane flat, so hair may lie over or through them.
- When a horse rests a hind leg its hip drops, and the back of the blanket does not follow.
- No saddler or horseman has looked at it. The repository's full suite was not run.
