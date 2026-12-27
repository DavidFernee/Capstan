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
| `programs/alive.cap`, `programs/living.cap` | asks a person to stand, set off, walk, bend their way, turn and stop, by the rules of keel-athletes' `lib/afoot`, and writes down what they did |
| `living.py` | packs that small, for many people: about 70 KB each |
| `web/life.js` | plays it: who is where, and every bone, with nobody moved but by their own feet |
| `web/crowd.js` | where walls are, who may go where, and what people do as they stand |
| `web/crowd_check.mjs` | sends thirty people round a yard, and holds that nobody is in a wall or in anybody else |
| `web/life_check.mjs` | gives everybody orders by dice, and holds that planted feet stay put |
| `web/look.html` | shows one, from any side, at any size |

## People who live

Nobody a page draws should stand like a post or glide. `life.js` holds the rules, so a page can't break them: it says where somebody should go, and never where they are.

```sh
OUT/alive 3104 0 > LIVES/3104.live             # about 3 s each
python3 research/keel-people/living.py LIST LIVES people.kll        # LIST: NUMBER WOMAN ..., one line each
node research/keel-people/web/life_check.mjs people.kll
```

```js
const life = new Life(bytes), p = life.somebody(0, { x, z, dir, luck });     // standing: they breathe, sway, shift their weight
p.does('phone', 8);  p.lets_go();  p.looks_at(x, y, z);  p.looks_away();     // what hands and heads do as they stand; held for 8 seconds
p.goes(way);  p.stays();  p.tick(dt);  p.write(rows, at);                       // then draw row `at` at p.x, p.z, p.dir
```

What is asked is done when a foot lands, so somebody walking needs up to a stride and a half to stop. `p.ahead` says how far, and `p.ahead_if_on` how far if they take one more step.

`web/crowd.js` is for more than one of them. `Ground` is given everything drawn that stands still, and finds the walls in it by itself; don't type in where walls are, or people walk through them the first time somebody moves a stall. `Crowd` lets somebody go only where they could still stop short of a wall and of everybody else. `Manners` gives people who stand something to do: groups talk one at a time and look at whoever does, others watch what goes past, look at a phone, fold their arms, wave or shift about. The top of the file shows how to call it.

```sh
node research/keel-people/web/crowd_check.mjs people.kll 60      # thirty people in a small yard with thin walls
```

The fifteen things hands do are in keel-athletes' `lib/gestures.cap`, which any Capstan program can use too.

Known limits: walking pace only, on flat ground; no running, stairs or sitting. The arms swing as each body's own did; hands that hold something are carried by the chest.

[FORMAT.md](FORMAT.md) says what is in the files.

`research/keel/keel rebuild light-people` builds the programs again when the people or the clothes have changed.

Needs: Python 3 with numpy, scipy, scikit-image, Pillow, trimesh, embreex, xatlas, fast-simplification, pymeshlab and meshoptimizer. pymeshlab also needs the system's libOpenGL (Debian and Ubuntu: `libopengl0`).

Known limits: hair is one closed shape with its strands painted on, and tufts and single locks over it; braids and locs have not been looked at. Clothes follow the body but don't swing. Each garment is made again as one closed skin, 3 mm fine, so what is thinner or smaller than that (a drawstring, a lace) is only in the picture. Give `people.sh` how your people hold themselves (`WAYS`), and sleeves are let fall as they fall with the arms down; without it they stay as they were cut. Skin and under layers that clothes hide are drawn as if a few centimetres farther off (FORMAT.md, byte 7), so they stay behind the clothes however somebody moves. A light person takes about seven minutes of one core to make, and the whole one up to 6 GB of memory. Not made yet: a face for each feeling, one size finer than the first, and one program that takes who, what they wear and what they do together.
