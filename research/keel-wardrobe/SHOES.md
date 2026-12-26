# Plain shoes

`lib/shoes.cap` makes five plain shoes: `trainer()`, `leather_shoe()`, `boot()`, `sandal()` and `slipper()`. Each takes colours (`shoe_coloured`), a material for its upper (`shoe_in`) and a foot length.

| call | what it gives |
|---|---|
| `shoe_made(g)` | a left shoe to draw, with its stitches and laces |
| `shoe_plain(g,16)` | the same shoe in 300 to 600 triangles, for a crowd |
| `shoe_alone(g,266)` | the shoe by itself, for physics, for a foot of so many millimetres |

## For physics

`lib/loose_shoe.cap` stands alone: a program needs that one file and a shoe's file, and no body. `shoe boot 266 > boot.ksh` writes one.
It gives a closed skin, what each corner weighs, the middle of the weight, how hard the shoe is to turn, grip dry and wet, how the heel gives, and the shoe bent at the ball of the foot.

## What the figures rest on

- **Weight** is worked out from each part's size and what its stuff weighs. What a stuff weighs is supposed, in the usual range; the first try came out up to 20% light against shoes that were weighed, and the uppers and soles were then made heavier within that range. So the weights agree with real shoes partly because they were set to.
- **Bending** is from Simeonov and others, in table 3 of PMC9518076. The leather shoe takes their low work shoe's figure. The sandal's and the slipper's are supposed.
- **Grip** is from Sigler and others, J. Res. Natl. Bur. Stand. 40 (1948) 339, on clean linoleum, by a swinging heel: good for comparing, not exact.
- How the heel gives, and how much of a blow comes back, are supposed.

## Limits

On one of the shared people: `wears(a, trainer(), 0)` after the pose (`lib/shoes_on.cap`, `$SHOES_ON` in `shoes_sources.sh`). Trainer, leather shoe and boot have been looked at on somebody standing; the slipper has not. The sandal needs a bare foot, so `wears` refuses it. The sole bends as the pose asks, but the shared rig here has no toe joint yet. The shape has been looked at in pictures and not measured on a real shoe. The designs are our own, with no maker's marks.

`check_shoes.sh` checks all of this in under a minute.
