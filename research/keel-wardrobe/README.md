# Keel wardrobe: plain garments, one library to a kind

A garment here is a plain one: a T-shirt, a pair of jeans, a polo. It takes a cloth, colours, a size and a fit, and is cut to any of the shared Keel people. Special pieces are built on top of these.
A garment can also be had **by itself**, with nobody in it, carrying what its cloth weighs and how it stretches, bends and grips, for the physics demonstrations.

## For physics

`lib/loose.cap` stands alone: a program needs that one file and a garment's file, and no body.

    if(let t=dir_read(here,name,LOOSE_MOST)){if(let g=loose_from(t)){Loose h=simpler(g,25); ... }}

It gives corners, triangles, threads (how long, and how hard each pulls), the ties of buttons and sewn plackets, what each corner weighs, and the cloth's bending, grip and thickness. `simpler` makes a light one that weighs the same.
A garment's file is written by `programs/loose.cap`: `loose jeans M 0 0 25 > jeans.klg`.

## The kinds

| file | what is in it |
|---|---|
| `lib/garment.cap` | what every garment shares: cloth, colours, size, fit, how much its seams weigh, how far it may stretch |
| `lib/shirts.cap` | `t_shirt`, `singlet`, `long_sleeved_top`, `jumper`, `sweatshirt`, `shirt`, `short_sleeved_shirt`, `polo` |
| `lib/trousers.cap` | `jeans`, `plain_trousers`, `tracksuit_trousers`, `shorts`, and for now `plain_skirt` and `plain_dress` |
| `lib/hats.cap` | cap, sun hat, bucket hat, drawn on a person |
| `lib/carried.cap` | sunglasses, hip bag, shoulder bag, backpack, drawn on a person |

Still to come: jackets, underwear and swimwear, socks, gloves, shoes; hats by themselves.
The cutting is `research/keel-modern`'s, which moves here as each kind is ready; its names go on working.

## What the figures rest on

Weight, stretch, bending and grip are typical of each kind of cloth and not measured on any one; only shear, and the friction inside cotton, linen, silk and wool, follow published means (see `research/keel-cloth`).
What seams, pockets and buttons add, how far a cloth may be drawn, and the sizes behind S, M and L are set by us. Jeans come out at about 540 g, on the light side.

## Limits

Women keep at least a bra and close shorts on under whatever they wear. The cuts belong to nobody, and there are no logos.

`check.sh` cuts thirteen garments by themselves, reads them back with `lib/loose.cap` alone and holds their weights to a range we set for ordinary ones.
