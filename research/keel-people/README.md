# Keel people

One of Keel's shared people, with what they wear, made into a file that a page or a crowd can draw by the hundred: four sizes, from about 23,000 triangles for somebody near to 640 for somebody far off, and two pictures that carry what so few triangles can't (colour, folds, pores, seams, stubble).

Nothing of anybody is made here. Bodies, faces, skin, hair and shoes come from `keel-athletes` and what it stands on, clothes from `keel-modern` and `keel-wardrobe`. When those get better, run this again: no program that uses the files has to change.

```sh
research/keel-people/make.sh TREE OUT          # compiles the two programs in a tree that has the people and the clothes
echo "3104 0 3 15" | research/keel-people/people.sh OUT PEOPLE      # NUMBER WOMAN HOME OTHER, one line each
```

That gives `PEOPLE/3104.klp`, `3104.webp` and `3104-slope.webp`. HOME and OTHER are places in keel-visage's `lib/folk`; 15 is none. The same number is always the same person until the shared classes change.

| Part | What it does |
| --- | --- |
| `programs/whole.cap` | writes a shared person out once, as fine as they are made |
| `lay.py` | makes the light shape and lays the fine person's looks on it |
| `programs/uniform.cap` | clothes for somebody at work, in the colours asked for, instead of their own |
| `people.sh` | many at once |
| `web/figures.js` | reads the files and draws any number of them with WebGL 2, on 66 bones |
| `web/look.html` | shows one, from any side, at any size |

[FORMAT.md](FORMAT.md) says what is in a file.

`research/keel/keel rebuild light-people` builds the programs again when the people or the clothes have changed.

Needs: Python 3 with numpy, scipy, scikit-image, Pillow, trimesh, embreex, xatlas, fast-simplification, pymeshlab and meshoptimizer. pymeshlab also needs the system's libOpenGL (Debian and Ubuntu: `libopengl0`).

Known limits: hair is one closed shape with its strands painted on, and tufts and single locks over it; braids and locs have not been looked at. Clothes follow the body but don't swing. Each garment is made again as one closed skin, 3 mm fine, so what is thinner or smaller than that (a drawstring, a lace) is only in the picture. Give `people.sh` how your people hold themselves (`WAYS`), and sleeves are let fall as they fall with the arms down; without it they stay as they were cut. Skin and under layers that clothes hide are drawn as if a few centimetres farther off (FORMAT.md, byte 7), so they stay behind the clothes however somebody moves. A light person takes about seven minutes of one core to make, and the whole one up to 6 GB of memory. Not made yet: a face for each feeling, one size finer than the first, and one program that takes who, what they wear and what they do together.
