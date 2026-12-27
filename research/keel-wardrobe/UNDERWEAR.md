# Underwear and swimwear

`lib/underwear.cap`: 19 bras and sports bras, 7 briefs and trunks, and 19 pieces of swimwear, for games and for physics by themselves. It is one kind of item in the wardrobe (see `README.md` there for the parts they share) and is cut from the same body everybody else in Keel has.

```
Underwear w = bra(BraKind.HighImpact).coloured(0x203A5C, 0xFFFFFF, 0xFFFFFF);
Loose l = bra_alone(w, 750, 3);                       // by itself: 75 cm round under the bust, a D cup, Australian 12D
Loose l = underwear_alone(briefs(BriefKind.Brief), womens(SizeLetter.M));
Loose l = simpler(l, apart_most(w));                  // fewer corners, for something that has to move at once
Sewn s = underwear_on(w, b);                          // cut to somebody, for lib/tailor's dress_in
```

`programs/underwear_alone.cap` writes one to a file that `lib/loose_read.cap` reads with no body beside it. `programs/on_a_stand.cap` draws one on a dressmaker's stand. `underwear.sh` checks them all.

## What is ours and what is not

- **The cuts** are general shapes that many makers use, taken from no maker's pattern, with no name or mark. All are opaque and for adults. Every bra covers the breast whole and every brief and swimsuit the seat.
- **Sizes** follow the European standard's rule, EN 13402-3: the band is the girth under the bust, 12 to 14 cm more over it is an A, and every 2 cm is another letter. Labels are Australian (65 cm is an 8).
- **Weights** of cloth are typical ones from `research/keel-cloth/lib/fabric.cap`. What wires, hooks, elastic and lining add is a guess for each kind.
- **What a bra holds**, and how a breast moves in each, is in `research/keel-cloth/lib/bra.cap` with its sources, and is not joined to these cuts yet.

## What the checks hold them to

It covers the bust or the seat, to within 6 mm at every place tried; it has the openings it should and no others, fine or light; nothing of it is in the skin; its straps last when it is made light; and in a runner's stride it stays out of the skin, with no more than 12 parts in 100 of its thread drawn past its limit. That limit, and the 12, are set by us. Made to a size, the band and the cup come out within 12 mm.

## Known faults

- Straps press as hard as they are pulled: by their own elastic and by a share of the breasts' weight (`lib/strap_load`, with its sources). They sink about 3 mm where the shoulder bends on an average build, and never more than 7, and hardly at all where they run straight, and the skin beside them rises (`keel-athletes/lib/pressed`). How soft a shoulder is has not been measured by anybody we found; a forearm's figure stands in for it.
- On the heaviest build tried, running, the upper arm presses 11 mm into her side as the two are drawn, and what lies between is held half way (`keel-athletes/lib/cloth_rules`). `underwear_checks` counts those corners by themselves. At the rim of that place, within 15 mm of the arm, the two are drawn melted into one, and the edge of every top tried on that build goes 3 to 4 mm into the crease. There a top is held to the trunk by itself, within 1 mm, and the check asks for that. On the heaviest man, running, long trunks go 2.4 mm into the fold between belly and thigh at some 25 corners, and that check fails.
- The slider and ring lie on the strap: it is not drawn double between them, and no skin shows through the ring.
- A strap lies on the skin all the way: it does not yet go straight across the hollow above the collarbone, as a tight strap does.
- Hooks, sliders, wires, zips and seams are in the weight and not in the shape.
- The shared women come out broad in the ribs and small in the cup for their weight: 62 kg and 1700 mm wears a 14AA. Larger cups are cut round a form with more to it, set by eye.
- A person of `research/keel-athletes` still draws a sports bra of its own under a singlet; one of these is worn in place of a top (`sleeve` 1), not under one.
- Drawn close, the largest cups show faint grey specks where the light grazes them.
- `underwear.sh` needs the rest of the wardrobe beside it (`sources.sh`, `lib/garment.cap`, `lib/loose.cap`), which is on the contemporary fashions branch at 288aefb8 or later.
