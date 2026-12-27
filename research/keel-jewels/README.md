# Keel jewels

Jewels made as a jeweller makes them, and photographed by following light. All of it is Capstan: the cuts, the metalwork, the light and the picture.

![Beside the real one](images/diamond-roses.jpg)

*Left: the Metropolitan Museum of Art's own photograph of a corsage ornament of 1880 to 1895 ([2276](https://www.metmuseum.org/art/collection/search/2276), public domain). Right: `rose_spray()`, drawn by this library.*

```
Jewel j=new_jewel();
j.wire(path,400,GOLD);                                   // thousandths of a millimetre
j.set_stone(at,out_,1500,CUT_OLD,DIAMOND,PLATINUM,6,0);  // six claws; 0 claws is grain set
j.pearl(at,3000,0xF3E9DC,700);
Pixmap p=photograph_jewel(j,view_of(mid,60000,700,700),0,700,3);
```

- **Stones** (`lib/stones`). A cut is the space inside all its faces: brilliant, old cut, rose cut, step cut. Red, green and blue are each followed through it by themselves, bent on the way in, turned back inside wherever they meet a face too flat to leave by, for up to twelve turns. The sparkle and the colours come from that; neither is painted on.
- **Bench** (`lib/bench`). Wire, raised plates, beads, claws, collars and pearls, in gold, rose gold, silver, blackened silver, platinum and enamel.
- **Lightbox** (`lib/lightbox`). Pale paper under a white tent with dark gaps, three soft lamps and eight hard ones.
- **Great jewels** (`lib/great_jewels`). Studies after celebrated pieces, each with its maker, place, year, background and source written above it. None is a copy, and none carries a house's name or mark. A piece is used only if it was shown or published before 1931 and its known designer died before 1955. So work by Cartier from 1909 is left out: its chief designer then, Charles Jacqueau, died in 1968.

| | After | Made |
|---|---|---|
| `rose_spray()` | Corsage ornament of wild roses, Tiffany and Co., New York | 1880 to 1895 |
| `wisteria_drops()` | Two wisteria brooches, Cartier, Paris | 1903 |
| `pearl_garland()` | Corsage ornament made for Nellie Melba, Cartier, Paris | 1902 |

![Wisteria](images/wisteria.jpg) ![Garlands and pearls](images/pearl-garland.jpg)

**Limits**

- Only the roses have been set beside a photograph of the real piece. The other two follow a written description, so their lines are ours and not the original's.
- The stones are too alike: real ones cut by hand are uneven. The metal is too clean and its edges too sharp.
- Light that passes through a stone is not carried on to the metal or paper under it, and stones do not show their neighbours.
- How much light coloured stones, enamel and pearls take up was set by eye. Bending and spreading are from published tables, credited in `lib/stones`.
- Slow: a picture 900 across with nine rays to a point takes three processors four to seven minutes.

`check.sh` builds the programs and runs the checks, in under a minute.
