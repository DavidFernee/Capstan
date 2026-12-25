# Starting the human medical work from here

For the session that builds Keel's human medical component. This says what already exists, how to use it, what it is not, and what
would help in return. Read [ACCEPTABLE-USE.md](ACCEPTABLE-USE.md) first: it binds the medical work too.

## Get going

```sh
make native                                                   # the Capstan compiler, once
python3 research/keel-k7/build_packs.py                       # every model, from both compiler back ends
research/keel-k7/build_host.sh                                # needs libegl-dev and libgles-dev
python3 research/keel-k7/tests/bodies.py                      # draws bodies in a plain covering: read its first lines for arguments
python3 research/keel-k7/tests/test_anatomy.py                # measures three hundred bodies, beside the surveys
```

With no graphics card: `export EGL_PLATFORM=surfaceless LIBGL_ALWAYS_SOFTWARE=1`. `sources.py` lists which files make up each program; a
library goes in after what it needs. Top-level names are unique across the whole program, private ones included.

## What there is

All of it is integer Capstan. People face -X with the left hand on +Z. Places in `anatomy`, `bare` and `evening` are tenths of a
millimetre in the rest pose; joints are millimetres; turns are 4096ths.

| You want | Use | Where |
|---|---|---|
| A person | `new Someone{...}.guest()`, `person_from(n)` | `lib/people/someone.cap`, `person.cap` |
| A body of a given height, weight, hips and bust | `sized(sex, measures(cm,kg,hips,bust), n)`: `Fits`, `Unusual` or `Impossible` | `lib/people/measured.cap` |
| What a tape and a scale say of a body | `measured_of(build)` | `lib/people/measured.cap` |
| Muscles and bony landmarks | `flesh(build, TRUNK or LIMBS)`: a `Body` of named rounded bars, melted into one surface | `lib/people/anatomy.cap` |
| A point on the skin | `skin_of(build).at(part, along, bearing, loose)`: a place, its two bones and their weight | `lib/people/bare.cap` |
| Which muscle lies under it | `muscle_under(...)` | `lib/people/anatomy.cap` |
| Eighteen joints to thirteen bones | `bone_matrices`, `muscles_of`, `carried_by` | `lib/people/skin.cap` |
| Bones for anything else | `skeleton()`, `pose_of()` | `lib/motion/skeleton.cap` |
| Posture, walking, work | `actor(...)`, `Posture.solve` | `lib/people/motion.cap` |
| What a shoulder and an elbow can do | `Chest`, `arm_to`, `least_ahead`, `least_out` | `lib/people/motion.cap` |
| Faces, sixteen body and thirteen face muscles | `lib/people/face.cap`, `expression.cap` | |
| Emotion over time | `feeling(n)` | `lib/people/feeling.cap` |
| Cloth that never lets skin through | `under_cloth`, `showing` | `lib/people/covered.cap` |

## What it is not

- **Not medical.** It is the outside of a body made to look right at a distance. Nobody clinical has reviewed any of it. Do not use it, or
  let it be described as fit, for diagnosis, treatment, dosing, device design or teaching anatomy.
- **No insides.** There are no organs, vessels or nerves, and no true bones: "bones" are thirteen moving frames. Muscles are bars placed for
  their effect on the skin, not by origin and insertion.
- **Lengths and girths are held to surveys; shapes are judged by eye.** `tests/test_anatomy.py` compares means and spreads with ANSUR II (US
  Army, 2012) and, for the neck, NIOSH. Soldiers are not the public, and neither survey is Australian. Necks are kept to the slim side of
  the tolerance on purpose.
- **Knees, hips, ankles, wrists, fingers and the spine have no limits yet.** Only the shoulder and the elbow do, and those are simplified.
- **Weight** is volume times one density, with fixed allowances for the head, hands and feet.

## Rules that are not to be loosened

1. **Everybody is an adult.** `Adult` cannot hold an age under eighteen, and `tests/test_grown.py` checks that the compiler says so.
2. **Everybody is clothed or covered.** `bare_of` lays a plain covering, and that is what anatomy is looked at in.
3. **No intimate poses, and no likeness of a real person without consent.** Patients' images and scans are likenesses, and are health
   information as well: none may come into this public repository, however they have been stripped of names.

Medicine has honest reasons to need more than this: children's anatomy, or a body uncovered. **Neither is to be added here by a session on its
own judgement.** Put the need to David, with a design that keeps it apart from anything that can be dressed, posed or animated (a cutaway, a
diagram, a chart of numbers), and wait for his decision.

## Working beside the rest

- Branch from `lane/keel/k7-mooring` and open your own draft. Do not push to that branch.
- Put new work in `lib/medical/`, with its own tests. If you need something in `lib/people` changed, make it a small separate commit and say so.
- These names will keep their meaning: everything in the table above. Shapes, colours and numbers inside them will change, so test against
  behaviour and not against pictures or exact vertices.
- Use data with an open licence, and record its source and licence beside it. Do not use ICT-FaceKit: David decided against its licence.

## What would help the rest of Keel

In order of use to us:

1. **Joint limits** for the knee, hip, ankle, wrist and spine, as `least_ahead` and `least_out` do for the shoulder, with sources.
2. **Bones and muscles by origin and insertion**, so that `anatomy.cap` can place its bars from them.
3. **How the shoulder blade and collarbone move** as the arm rises. The joint is now simply raised 44 mm.
4. **Gait and balance**: where the weight is, what each foot carries, how a turn is held on one leg. A dancer is next here, and needs it.
5. **Skin**: how light scatters in it at different depths of colour, and how it ages.
6. **Faces**: proportions by age and sex from openly licensed data, and which muscle pulls what where.
