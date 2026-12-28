# Yoga and Pilates

Twelve yoga poses and eight Pilates mat exercises for any Keel person. Each is worked out for the body that does it: long legs stand wider, thick thighs keep the hands further apart, and a stiff body folds less and puts its hands where it can reach.

```
Placed_ w=yoga_at(body,YOGA_TREE);               w.p the pose, w.hip where the hips are, w.rig(body) the bones, with the floor at nothing
Placed_ w=pilates_at(body,PILATES_TEASER,600);   an exercise at any moment, 0 where it starts to 1000 where it is furthest
Physique supple=body.limbered(900);              0 as most people are, 1000 after years of stretching: it changes `body` itself
int mm=off_balance_(body,rig);                   how far their weight is outside whatever touches the floor
```

Yoga: chair, tree, warrior two, triangle, warrior three, downward dog, cobra, standing forward fold, low lunge, boat, bridge, child's pose.
Pilates: the hundred, one leg stretch, spine stretch, teaser, swimming, leg pull facing down, side kick, shoulder bridge.

`lib/grounded.cap` underneath them is for every sport: it lays a trunk on the floor, lets a leg down until it rests, and says whether somebody would stay where they are. `$GROUNDED`, `$YOGA` and `$PILATES` in `sources.sh`.

| Program | What it does |
| --- | --- |
| `floor/programs/floor_checks` | 936 poses: six builds from 49 to 97 kg, stiff, middling and supple. It fails if a joint is past its end, a limb is in another, somebody would topple by more than 30 mm, or a part is more than 12 mm under the floor |
| `floor/programs/floor_look` | all of them as jointed wooden figures, in under a second |
| `floor/programs/floor_felt` | how far the skin itself is from the floor, part by part, mm. Half a minute a pose |
| `floor/programs/mat` | one person photographed on a mat; a new number for every picture. Ten minutes or more; a tenth number, NEAR, goes close to the chest and shoulders |

## Clothes

`floor/lib/class.cap` picks what each person wears from `keel-wardrobe`: leggings or close shorts; a sports bra or a crop top; over it, for half the women, a close tank, a loose gym tank or a loose T-shirt; for men a close or a loose T-shirt, and often loose shorts. The shared bra and briefs are under it all, and nothing leaves them out: a sports bra or crop top that covers the breasts in full takes the bra's place.

`dressed_closely(athlete,layers,paints,0)` in `keel-wardrobe/lib/close_dress.cap` puts it on, for any program. It cuts the clothes to the person, takes them into the pose, draws elastic edges on to the skin (`gripped_`: cloth pulled straight from the seat to the back of a lifted thigh otherwise stands 20 mm off it), and lets hems hang. `floor/sources.sh` lists the files, and `whittle.py` keeps the program under the compiler's limit.

How far the loose tops stand off, standing still (`floor/programs/hang_look`), mm, beside scans of men in shirts:

| Where | our man, T-shirt | our woman, T-shirt | our woman, gym tank | measured |
|---|---|---|---|---|
| chest, front | 6 | 13 | 13 | 7 |
| waist, front | 24 | 27 | 25 | 14 |
| belly | 19 | 25 | 21 | 12 |
| small of the back | 24 | 27 | 27 | 32 to 35 |

Measured: loose shirts on men, core.ac.uk document 229216499. A second study of a male mannequin, https://proc.3dbody.tech/papers/2010/10107_38frackiewics.pdf, has 6 to 9 mm nearly all over in a close T-shirt and more than 30 mm at the lower back. No study found has women region by region. So ours hangs too evenly front and back: a real shirt falls back on to the belly and stands further off behind.

In downward dog the gym tank stays at the hips behind and falls to the waist in front, and the T-shirt's hem rises to the waist, as in photographs of classes on Wikimedia Commons, looked at by eye. A T-shirt used to slide up to the shoulders there: raised arms took the sides of the trunk with them as well as the sleeves (`cut_sleeved_` in `lib/tailor.cap`).

## Against what was measured

Joint angles of healthy adults in the sun salutation: Mullerpatan and others, 2019, https://doi.org/10.4103/ijoy.IJOY_26_18. Ours are for one woman of 1.64 m, supple 700. Nothing here was made to fit: the checks print NOT YET beyond 15 degrees, which is our own margin.

| Pose | Joint | Ours | Measured |
| --- | --- | --- | --- |
| Forward fold | spine, hip, knee | 51, 97, 9 | 57, 83, 5 to 8 |
| Downward dog | spine, ankle, elbow | 32, 34, 10 | 37 to 40, to 29, 22 to 27 |
| Downward dog | hip | **88** | 49 to 67 |
| Cobra | spine, hip | -41, -10 | -30, -15 |
| Cobra | knee, elbow | **0, 75** | 20, 27 |
| Low lunge | spine, front hip, knee, ankle | 17, 131, 120, 29 | 13, 140, 114 to 126, 26 to 30 |
| Low lunge | back knee | **58** | 32 to 38 |

The bold ones are not like the study. In our cobra the hands are by the ribs and the elbows bent, where the people measured had nearly straight arms. Our back knee in the lunge rests on the mat. The dog's hip we cannot explain: the study's angle between trunk and thigh is much more open than in the photographs we looked at, where the angle between legs and back is about 80 degrees, and ours is close to those.

The other poses have only been compared by eye, with photographs on Wikimedia Commons (warrior three, downward dog, boat, triangle). Nothing was copied from them. The Pilates exercises are from the list in Joseph Pilates' *Return to Life Through Contrology* (1945); we found few free photographs of them, so their shapes are the least certain.

## What is ours

How far a stiff or a supple body goes in each pose; how long an exercise lasts, but for the hundred's beat; that a back or a seat flattens under the weight to six tenths of its half thickness; the 30 mm and 12 mm the checks let by.

## What is wrong

- The poses are shapes held still. Nobody moves from one to the next by their muscles yet, and nobody wobbles.
- The trunk bends in two places, so a rounded back looks like two straight pieces with a bend between them.
- Contact with the floor is worked out with rods for limbs, set by what `floor_felt` measured on the skin of one woman: bare soles lie 1 to 9 mm into the mat all the way along, and palms come within 15 mm of it. Seats, backs and bellies go up to 27 mm into it, since flesh does not flatten on the mat, or against other flesh.
- The shared bare foot now reaches the ground by itself (`r.unshod`), so the poses no longer bring the ankle down for it. Bare toes bend at the ball, but only when a still is drawn: `floor_felt` measures them before they bend, so it puts the foot of the leg pull 53 mm under the floor when it is not.
- The briefs everybody wears came through leggings at the fold of the hip, in the color of the top. What clothes lie close over is now left out (`stood_beneath_` in `lib/person.cap`); looked at in boat pose.
- In child's pose a close tank has a slit about 25 mm long at the fold of the hip, and its front hem is a little rough where the belly lies on the thighs. Before, it was torn to a fringe there.
- The breath that belongs with each movement is not there.
