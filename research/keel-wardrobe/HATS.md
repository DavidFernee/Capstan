# Hats

Plain cuts that belong to nobody: no badge, no maker's mark, no team. Each is made to the head it goes on, so it fits whoever `anyone` gives.

| kind | what it is |
|---|---|
| `CAP` | six panels that stand up, a curved peak, moulded snaps behind |
| `FLAT_PEAK` | taller, a flat peak |
| `SOFT_CAP` | low and unstiffened, a well bent peak, a cloth strap and a steel buckle |
| `TRUCKER` | one broad front panel, four of mesh behind |
| `BUCKET`, `SUN_HAT` | a wall and a flat top; a brim of 57 mm that falls, or of 92 mm that waves |
| `FELT_HAT` | a pinched crown, a ribbon, a brim snapped down in front |
| `BEANIE` | knitted in 84 ribs, its foot turned up |

Caps have what sewn ones have: panels that meet in drawn-in seams, two rows of stitches beside each, an eyelet to a panel, a button, a bound opening at the back, a sweatband, and a peak of cloth over board with its rows of stitches.

## Putting one on

After `a.enter(camera)`, because a hat is made to the head as it stands:

    c.stand(hat_on(a, kit, CAP));                                          // one cloth, from paints
    c.stand(hat_worn(a, hat_cut(TRUCKER), hat_cloths(crown, peak, trim))); // three; trim is the button, eyelets, thread and strap
    hair = beneath_hat(hair, a, hat_cut(TRUCKER));                         // the hair without what would come through

`HatCut` is plain numbers (how tall, how long the peak is, how far it bends), so a new cut is a kind with one or two of them changed. `a.few` above 1 gives a light one for a crowd, without stitches, eyelets or sweatband. `programs/hatted.cap` shows all of it.

`hat_room(hat_shape(a, cut))` gives the room inside as a table, for laying hair under a hat.

## What the figures rest on

A maker's measurements of a tall cap (sanmar.com/p/72788, read 26 December 2026): a peak of 70 mm, 171 mm from the button down to it, two front panels 187 mm across. Bucket hats there (38788, 38789 and 7677) have brims of 51 to 60 mm. The opening, the strap, the sweatband, the board in the peak, and the brims of the sun hat and felt hat are by eye.

## What it does not do yet

Hair is gathered in under the edge by a simple rule, and what would come through is left out; big hair does not push a hat up. A hat does not move by itself on somebody running. By itself (`lib/headwear.cap`), a brim or peak is as soft as the crown.

`programs/hat_stand.cap` photographs one on a plain head; `programs/hat_fits.cap` measures how much room there is between skin and cloth, all over, for a run of people.
