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
| `lib/socks.cap` | `ankle_sock`, `crew_sock`, `long_sock` |
| `lib/gloves.cap` | `knitted_glove`, `leather_glove` |
| `lib/leathers.cap` | what is worn on a motorcycle: `motorcycle_kit()`, put on anybody with `in_leathers(athlete,kit,paints)`. Unfinished, see below |
| `lib/hats.cap` | nine hats to put on a person: see `HATS.md` |
| `lib/hat_hair.cap` | presses the hair of whoever puts a hat on; `lib/hat_no_hair.cap` stands in for it where nobody has any |
| `lib/headwear.cap` | `cap`, `flat_peaked_cap`, `soft_cap`, `sun_hat`, `bucket_hat`, `beanie`, by themselves |
| `lib/carried.cap` | sunglasses, hip bag, shoulder bag, backpack, drawn on a person |
| `lib/stretch.cap` | close clothes for ballet, yoga and the gym: `leotard` (five kinds), `tights`, `leggings`, `mens_leggings`, `cycling_shorts`, `exercise_bra`, `crop_top`, `close_tank`, `close_tee` |
| `lib/stretch_look.cap` | how cotton jersey, nylon with elastane, ribbed knit and satin take light |

Stretch clothes are cut and worn as underwear is, and `sewn_stretch` finishes them: turned hems 8 mm deep, a waistband of 34 mm, a thickness, and a place on the knit for every corner, so that the ribs run down each piece and turn at its seams. `programs/stretched.cap` shows them on a plain form and Its last number is how many corners a piece may have, 0 for all: at 9,000 for a leotard, 14,000 for tights or leggings and 5,000 for a leg warmer, a dancer's clothes come to about 70,000 triangles, for a film or a live page. A top without sleeves stays against the side of the chest when the arms go up. `lib/over_dancewear.cap` has leg warmers and a short wrap skirt; call `lies_over(skirt,felt,7)` before it is drawn, so that no thigh shows through. Take `$DANCED`.
`programs/danced.cap` on people. They are heavy, about a million triangles a piece, and are not yet garments that `dress` or `wears_kit` can take.

Underwear and swimwear (`lib/underwear.cap`, by the historical fashions session) are described in `UNDERWEAR.md` and checked by `underwear.sh`. Shoes are being written by the sneakers session.
## On somebody

A kit, a uniform or an outfit is a list of these garments, and nothing else. There are two ways to put a list on:

- `wears_kit(a,list,p)`, in `lib/kit.cap`, for a top or a playing dress, and something on the legs. It is small: a whole game with its athletes has room for it. In a program's list of files, take `$NAMED` from `research/keel-modern/sources.sh`, then `lib/kit.cap`.
- `dress(a,outfit_of(list),p)`, in `research/keel-modern/lib/dressing.cap`, for anything, jackets and dresses too.

What is pulled on is cut in `research/keel-athletes/lib/tailor.cap` and what opens down the front in `research/keel-modern/lib/shirt.cap`. The sports that call `cut_top`, `cut_shorts`, `cut_vest`, `cut_guernsey` and `close_shorts` are given the same cuts, so a better cut reaches everybody.
By itself, for physics, a garment is laid out by `lib/by_itself.cap`.

Motorcycle clothes (`lib/leathers.cap`) are not garments that `dress` can take: a jacket, trousers, gloves, boots, a neck tube and a helmet are cut from the body in its rest pose and carried by its bones. Take `$LEATHERED`; `programs/leathered.cap` pictures them on `anyone`. It was written and looked at on people number 4 (b9e0b19c2), on four of them. Known faults, 27 December 2026: when an ankle bends, a dark patch shows through the front of the boot; without a helmet the neck tube goes up over the mouth and nose; and the end of a sleeve flares at a bent wrist. No program uses it yet, and it needs people number 4 or later: with the older people on this branch it does not build (`Athlete` there has no `clothes`).

## What the figures rest on

Weight, stretch, bending and grip are typical of each kind of cloth and not measured on any one; only shear, and the friction inside cotton, linen, silk and wool, follow published means (see `research/keel-cloth`).
What seams, pockets and buttons add, how far a cloth may be drawn, and the sizes behind S, M and L are set by us. Jeans come out at about 540 g, on the light side.

## Limits

Women keep at least a bra and close shorts on under whatever they wear. The cuts belong to nobody, and there are no logos.

A brim is as soft as the crown, a cap by itself weighs about 30 g because the board in its peak and its sweatband are left out, a jacket has no lining or wadding, and fingers of a glove are parted with a few slits, tied, where the cut had joined them.

`check.sh` cuts thirty-one garments by themselves, reads them back with `lib/loose_read.cap`, and holds their weights to a range we set for ordinary ones and their openings to a count: four in a T-shirt, three in a pair of jeans. It also puts every hat on eight people's heads and fails if skin comes through one, and holds the hair of two of them to staying inside.
