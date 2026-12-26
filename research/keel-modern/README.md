# Keel modern

Contemporary clothes for Keel's people, beginning with a shirt that buttons down the front and a sailing jacket. Research, written in Capstan.

David asked, on 26 December 2026, to see shirts worn open "with all different button combinations", and sailing jackets that take the rain as cloth would.

## What is here

| File | What it does |
| --- | --- |
| `lib/hanging.cap` | Cloth in several layers that hangs on somebody: bands and collars stiffer than the rest, one front lying over the other, buttons, rain soaked up |
| `lib/shirt.cap` | The cut of a shirt and of a sailing jacket to anybody of `research/keel-athletes`, and which buttons are done up |
| `lib/cottons.cap` | What poplin, chambray, oxford, a coated shell, a button and a drop of water look like, dry and wet |
| `lib/drops.cap` | Drops standing on a coated shell |
| `lib/fewer.cap` | The same hung cloth in far fewer corners, for a game or a phone |
| `programs/photo.cap` | Photographs of somebody in a shirt or jacket, once for each way of doing it up |
| `programs/checks.cap` | Hangs one and measures it |
| `programs/hang.cap` | A quick look at the cloth on a plain clay figure, to work by; a woman's is drawn without the figure |
| `programs/handed.cap` | Jackets for Enterprize's crew, written down for the ship's own program |

The people, their hair, their jeans and the camera are those of `research/keel-athletes`, used as they are, so an improvement there arrives here by itself.
One line is added to its `kit_look` as it is read (`sources.sh`), which sends cloths numbered 40 or more to `lib/cottons.cap`.

## How an open shirt comes about

Nothing in the program says how wide a shirt opens. Seven buttons are seven threads between the two fronts, and each may be there or not, so all 128 combinations can
be asked for. Where buttons are missing a hand draws the fronts apart for three tenths of a second and lets go. The cloth's weight, the slope of the shoulders, the chest, friction, and the
stiffness of the bands and collar do the rest.

FIGURES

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
