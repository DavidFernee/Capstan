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
| `SLOUCH` | khaki felt, the left of its brim pinned up against the crown, and a band of cotton in seven pleats. It isn't one of the hats picked from by number, and wears no badge |

Caps have what sewn ones have: panels that meet in drawn-in seams, two rows of stitches beside each, an eyelet to a panel, a button, a bound opening at the back, a sweatband, and a peak of cloth over board with its rows of stitches.

## Putting one on

After `a.enter(camera)`, because a hat is made to the head as it stands:

    c.stand(hat_on(a, kit, CAP));                                          // one cloth, from paints
    c.stand(hat_worn(a, hat_cut(TRUCKER), hat_cloths(crown, peak, trim))); // three; trim is the button, eyelets, thread and strap

That is all. Either one presses the hair of whoever puts it on, so hair never comes through (`lib/hat_hair.cap`). `beanie_on` and the outfits of `research/keel-modern` do the same. Put it on again each time they enter a camera.

What the hair does depends on the hair. A hat is made for the head and is pulled down on it. Short, fine or straight hair lies flat under it and the hat stays where it is. A lot of hair, or coils that hold each other off, first holds the cloth off the head, where it is soft, and then lifts the hat, by 18 mm at most (judged). Hair comes out from under the edge lying flat and a little drawn in, and opens out from there, straight hair late and coils soon. A tail goes out by the opening on its way down from its tie.

`HatCut` is plain numbers (how tall, how long the peak is, how far it bends), so a new cut is a kind with one or two of them changed. `a.few` above 1 gives a light one for a crowd, without stitches, eyelets or sweatband. `programs/hatted.cap` shows all of it.

For hair that a program draws or moves itself, `hat_room(hat_shape(a, cut))` gives the room inside as a table, and the hair library presses hair into it (`research/keel-hair/onto/under_hat.cap`):

    HatShape w = hat_shape(a, cut);        HatRoom room = hat_room(w);
    HatPress t = hat_press(a.clay, w.f, room.out, room.tall, room.gap, room.gap_tall, room.strap);
    int up = t.rides(hair, own.is_);
    if (up > 4 * PER_MM) { w.lift(up);     t = hat_press(a.clay, w.f, room.out, room.tall, room.gap, room.gap_tall, room.strap); }
    c.stand(hat_worn_as(a, w, cloths));    c.stand(t.pressed(hair, goes_out_behind(own.cut_)));

`HatRoom.strap` says how far up the strap across the opening goes: hair may swell and tails may come out only above it. `beneath_hat` is the older and quicker way: it leaves out what would come through.

A list of files with people in it needs `under_hat.cap` and `lib/hat_hair.cap` beside `lib/hats.cap`, as `WARDROBE` in `research/keel-modern/sources.sh` has them; for people without hair, `bald` puts `lib/hat_no_hair.cap` there instead.

## How they sit

Set by eye on 27 December 2026 against photographs of people wearing such hats in Wikimedia Commons (its categories for men and women in baseball caps, men in knit caps and people in bucket hats), which were looked at and not kept. A cap's edge comes to the tops of the ears; its crown keeps its shape in front (`hug`) and lies on the head behind (`hug_behind`). A beanie lies on the head all over, `clear` off it, comes to just over the brows and goes over the tops of the ears (`tilt`), with a little left over behind the top (`slack`). A hatter puts a hat just over the brows and ears, snug and not tight (lockhatters.com, how a fedora should fit); an American maker says about 25 mm over the brows for a cap's band (notchgear.com).

## What the figures rest on

A maker's measurements of a tall cap (sanmar.com/p/72788, read 26 December 2026): a peak of 70 mm, 171 mm from the button down to it, two front panels 187 mm across. Bucket hats there (38788, 38789 and 7677) have brims of 51 to 60 mm. The opening, the strap, the sweatband, the board in the peak, and the brims of the sun hat and felt hat are by eye.

## What it does not do yet

Hair that swings, on somebody running, is not pressed by itself; its program has to do as above for each picture. A hat does not move by itself on somebody running. By itself (`lib/headwear.cap`), a brim or peak is as soft as the crown.

`programs/hat_stand.cap` photographs one on a plain head; `programs/hat_fits.cap` measures how much room there is between skin and cloth, all over, for a run of people. `programs/hat_hair.cap` counts the places of somebody's hair that are outside the cloth, in every kind.
