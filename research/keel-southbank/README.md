# Keel Southbank

The buildings along the south bank of the Yarra in Melbourne, 83 of them, from beside Hamer Hall down to the exhibition centre. Made as the
background of the rowing page (`research/keel-rowing`), and usable by any other scene set there.

![From a boat](images/from-the-river.jpg)
![From Birrarung Marr](images/from-birrarung-marr.jpg)

Hamer Hall, the spire, Princes Bridge, the trees and the crew in these pictures are other libraries' work, drawn by the rowing page.

```java
Southbank s = southbank().built();          // every building: 22,555 triangles
Southbank s = southbank().light().built();  // tall and near ones, plainer: 9,271, for the river's reflection
s.down();                                   // a triangle to a line: kind colour x y z x y z x y z, in millimetres
```

`check.sh` builds it with the native compiler, checks it and writes both versions into `build/`.

- `lib/survey.cap`: the city's own outlines and heights. Written by `tools/cut.py`.
- `lib/fronts.cap`: what each building is faced with. `lib/southbank.cap`: puts them up. `lib/shapes.cap`: points and outlines.
- `web/fronts.js`: draws the windows, floors and white lines where each pixel is, so they cost no triangles.
- `web/into_page.py`: puts both versions into the rowing page's `world.bin` and takes out the 92 plain blocks that stood there
  (`web/replaces.csv` lists them). Together they add 1.3 MB.

## How tall ours are

Metres from the street to the top, taken off what is drawn. Ours come from the survey, not from the published figures.

| | Ours | Published |
|---|---|---|
| Australia 108 | 316.5 | 316.7 |
| Eureka Tower | 297.5 | 297.3 |
| Prima Pearl | 253.5 | 254 |
| Freshwater Place | 204.5 | 205 |
| 2 Southbank Boulevard | 159.0 | 160.8 |
| 50 City Road | 131.5 | 131 |
| 30 City Road | 106.5 | 111 |
| Langham hotel | 84.5 | 88 |

30 City Road and the Langham are 4 m short of what is published. We don't know which is right, or whether each counts from another street.

## What is known and what is supposed

- **Surveyed:** every outline and height, setbacks included, as they stood in May 2023.
- **Looked at in photographs:** the fronts of 24 buildings. Eureka Tower's gold crown, slant and red stripe, Australia 108's star and
  Melbourne Square's bronze edge were placed by setting our picture beside a photograph from the same spot; good to a metre or two.
- **Supposed:** the other 59 fronts. Each has a plain front of its age and use. How far apart windows and floors are is supposed
  everywhere but Eureka and Australia 108, where it is read off photographs. So is how high the footbridge and its arch stand.

## Left out

- Names, signs and logos, on purpose.
- Esso House, which the survey still has: it was pulled down by April 2025.
- The Queensbridge Building (209 m, 2025): newer than the survey, and no outline of it was found.
- Crown's gas towers: no height was found. The promenade, its trees and what is inside the windows.
- Sandridge and Queens Bridges.

In the rowing page the river stops at the footbridge, so Southbank is made to be seen from upstream, over Princes Bridge. A drawing made in
software took 12 to 30 parts in 100 longer with it than without; no phone has been tried.
