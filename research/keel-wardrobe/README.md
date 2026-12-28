# Keel wardrobe: plain garments, one library to a kind

A garment here is a plain one: a T-shirt, a pair of jeans, a polo. It takes a cloth, colours, a size and a fit, and is cut to any of the shared Keel people. Special pieces are built on top of these.
A garment can also be had **by itself**, with nobody in it, carrying what its cloth weighs and how it stretches, bends and grips, for the physics demonstrations.

## For physics

`lib/loose.cap` and `lib/loose_read.cap` need no body: a program takes the four files of `$LOOSE` in `sources.sh` and a garment's file. Files are text since 27 December 2026; older ones, of bytes, are refused and have to be made again.

    if(let t=dir_read(here,name,LOOSE_MOST)){if(let g=loose_from(t)){Loose h=simpler(g,25); ... }}

It gives corners, triangles, threads (how long, and how hard each pulls), the ties of buttons and sewn plackets, what each corner weighs, and the cloth's bending, grip and thickness. `simpler` makes a light one that weighs the same.
A garment's file is written by `programs/loose.cap`: `loose jeans M 0 0 25 > jeans.klg`.

## The kinds

    PlainGarment g=polo().coloured(0x203A5C,0xFFFFFF,0xFFFFFF).undone(2);
    Loose l=shirt_alone(g,mens(SizeLetter.L));

| file | what is in it |
|---|---|
| `lib/garment.cap` | what every garment shares: `in_cloth`, `coloured`, `looser`, `long_`, `undone`, `unzipped`, and for what opens down the front `fit`, `long_sleeves`, `collar_up`, `tucked`; sizes `mens` and `womens`; what its seams weigh and how far it may stretch |
| `lib/shirts.cap` | `t_shirt`, `singlet`, `long_sleeved_top`, `jumper`, `sweatshirt`, `shirt`, `short_sleeved_shirt`, `polo` |
| `lib/trousers.cap` | `jeans`, `plain_trousers`, `tracksuit_trousers`, `shorts` |
| `lib/skirts.cap` | `short_skirt`, `plain_skirt`, `long_skirt`, `sleeveless_dress`, `dress_plain`, `long_dress` |
| `lib/jackets.cap` | `denim_jacket`, `coat`, `hooded_top`, `quilted_jacket`, `sailing_shell`; their cuts are in `lib/cuts.cap` |
| `lib/sports.cap` | `playing_singlet`, `playing_shirt`, `training_top`, `playing_shorts`, `long_playing_shorts`, `playing_vest` (basketball), `playing_dress` and `under_dress_shorts` (netball), `guernsey` and `close_playing_shorts` (women's football); `numbered(7)` puts a number on the back |
| `lib/tunics.cap` | `service_tunic`, a soldier's tunic of about 1903 to 1918: stand and fall collar, four flapped pockets, shoulder straps, a pleat down the back |
| `lib/breeches.cap` | `riding_breeches`, corded, full in the thigh and close below the knee |
| `lib/leather_leggings.cap` | `leather_leggings`, from the ankle to below the knee, over the ends of breeches |
| `lib/bandolier.cap` | a leather waist belt, and a bandolier of nine pouches over one shoulder |
| `lib/straps.cap` | what those are made with: a strap drawn tight round somebody, which draws the clothes in under it; pouches, buckles, studs, and patches cut from a garment's own cloth |
| `lib/plume.cap` | `emu_plume`, for the side of a hat, blown by the wind |
| `lib/light_horse.cap` | all of these on one person in any pose, standing or in the saddle: `as_light_horseman(athlete,paints,wind,frames,none)` |
| `lib/socks.cap` | `ankle_sock`, `crew_sock`, `long_sock` |
| `lib/gloves.cap` | `knitted_glove`, `leather_glove` |
| `lib/hats.cap` | ten hats to put on a person: see `HATS.md` |
| `lib/hat_hair.cap` | presses the hair of whoever puts a hat on; `lib/hat_no_hair.cap` stands in for it where nobody has any |
| `lib/headwear.cap` | `cap`, `flat_peaked_cap`, `soft_cap`, `sun_hat`, `bucket_hat`, `beanie`, by themselves |
| `lib/carried.cap` | sunglasses, hip bag, shoulder bag, backpack, drawn on a person |
| `lib/stretch.cap` | close clothes for ballet, yoga and the gym: `leotard` (five kinds), `tights`, `footed_tights`, `tights_in_shoes`, `leggings`, `mens_leggings`, `cycling_shorts`, `exercise_bra`, `crop_top`, `close_tank`, `close_tee` |
| `lib/hose.cap` | tights under other things: `worn_inside(tights,over)` leaves out what a leotard, a slipper or anything else covers and lays the rest beneath it; `shown_past(shirt,jacket)` leaves out what nobody can see of something loose under something that stands off it; `skin_dye(melanin,paints)` dyes them to match their wearer |
| `lib/suits.cap` | `suit_trousers`, with a crease pressed in (`cut.pressed`), and `suit_jacket`, `double_breasted_jacket`, `evening_jacket`: plain garments by name, tailored by `lib/tailored.cap` when they are put on somebody |
| `lib/road_wear.cap` | for a road bicycle: `cycling_jersey`, `winter_jersey` (long sleeves) and `road_shorts`. A jersey is longer behind, has a low collar, a zip in front and three pockets across the small of the back |
| `lib/road_shoe.cap` | `wears_road_shoes(athlete,colour)`: stiff shoes with a dial and a cleat, on anybody's feet; `road_shoe` for one of them |
| `lib/over_dancewear.cap` | what goes over those: `leg_warmers`, `practice_skirt`, and loose for class `warm_up_trousers`, `warm_up_shorts`, `practice_tee`, `practice_vest`; for a mat, nearer the body and longer, `class_tee`; and `gym_tank` in three fits that hang from the shoulders and the bust: `TankFit.Skimming`, `Regular`, `Relaxed` |
| `lib/close_dress.cap` | `dressed_closely(athlete,layers,paints,0)`: one call that puts stretch clothes, and loose ones over them, on anybody in any pose; `wears_close(athlete,set,paints)` with nothing loose; `cut_closely` once and `puts_on` for one pose after another |
| `lib/strap_load.cap` | how hard a bra's straps and band press her, from the weight of her own breasts, and how far that sinks them in; `programs/strap_checks` holds it to what has been measured on women |
| `lib/strap_fittings.cap` | the slider and the ring of an everyday bra's straps |
| `lib/stretch_look.cap` | how cotton jersey, nylon with elastane, ribbed knit and satin take light |

Stretch clothes are cut and worn as underwear is, and `sewn_stretch` finishes them: turned hems 8 mm deep, a waistband of 34 mm, a thickness, and a place on the knit for every corner, so that the ribs run down each piece and turn at its seams. `programs/stretched.cap` shows them on a plain form and `programs/danced.cap` on people. Whole they are heavy, about a million triangles a piece; the last number of `sewn_stretch` is how many corners a piece may have, 0 for all: at 9,000 for a leotard, 14,000 for tights or leggings and 5,000 for a leg warmer, a dancer's clothes come to about 70,000 triangles, for a film or a live page. A top without sleeves stays against the side of the chest when the arms go up. `lib/over_dancewear.cap` has leg warmers and a short wrap skirt; call `lies_over(skirt,felt,7)` before it is drawn, so that no thigh shows through. Take `$DANCED`.

Whoever wears several gives each the ones beneath it with `beneath_all`, so that a tank top lies over both a bra and leggings. Before a leotard is finished, `no_band_under` takes the waistband off the tights beneath, or it shows as a ridge. A leotard over tights goes the other way: finish the leotard over nothing, and lay the tights beneath it with `worn_inside`, or their waistband shows through it as a line. Loose things are cut with `loose_on`, laid clear of the body with `lies_over` and of close clothes beneath with `over_hollows`. Under `footed_tights` the feet's own skin is left out (`without_feet`), since toes are finer than cloth can follow. Every woman of the shared body has a bra: hand her finished bra or leotard to `own_tops` before she is drawn and it takes that one's place, if it lies over both breasts in full; otherwise she keeps both. `programs/danced.cap` does all of this, for eleven sets of clothes.
They are not yet garments that `dress` or `wears_kit` can take.

Underwear and swimwear (`lib/underwear.cap`, by the historical fashions session) are described in `UNDERWEAR.md` and checked by `underwear.sh`. Shoes are being written by the sneakers session.

A tutu, pointe shoes and soft slippers for any dancer are described in `DANCEWEAR.md` and checked by `check_dancewear.sh`.
## On somebody

A kit, a uniform or an outfit is a list of these garments, and nothing else. There are two ways to put a list on:

- `wears_kit(a,list,p)`, in `lib/kit.cap`, for a top or a playing dress, and something on the legs. It is small: a whole game with its athletes has room for it. In a program's list of files, take `$NAMED` from `research/keel-modern/sources.sh`, then `lib/kit.cap`.
- `dress(a,outfit_of(list),p)`, in `research/keel-modern/lib/dressing.cap`, for anything, jackets and dresses too.

What is pulled on is cut in `research/keel-athletes/lib/tailor.cap` and what opens down the front in `research/keel-modern/lib/shirt.cap`. The sports that call `cut_top`, `cut_shorts`, `cut_vest`, `cut_guernsey` and `close_shorts` are given the same cuts, so a better cut reaches everybody.
By itself, for physics, a garment is laid out by `lib/by_itself.cap`.

## What the figures rest on

Weight, stretch, bending and grip are typical of each kind of cloth and not measured on any one; only shear, and the friction inside cotton, linen, silk and wool, follow published means (see `research/keel-cloth`).
What seams, pockets and buttons add, how far a cloth may be drawn, and the sizes behind S, M and L are set by us. Jeans come out at about 540 g, on the light side.

## Limits

Women keep at least a bra and close shorts on under whatever they wear. The cuts belong to nobody, and there are no logos.

A brim is as soft as the crown, a cap by itself weighs about 30 g because the board in its peak and its sweatband are left out, a jacket has no lining or wadding, and fingers of a glove are parted with a few slits, tied, where the cut had joined them.

`check.sh` cuts thirty-one garments by themselves, reads them back with `lib/loose_read.cap`, and holds their weights to a range we set for ordinary ones and their openings to a count: four in a T-shirt, three in a pair of jeans. It also puts every hat on eight people's heads and fails if skin comes through one, and holds the hair of two of them to staying inside.
