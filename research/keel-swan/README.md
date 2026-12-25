# Keel swan

A ballerina who dances *The Dying Swan* on a stage: the dancer, her costume, the scenery, the stage light and the film. An early version.

- **The dance** is Fokine's 53 movements, from his own account of 1925, set to Saint-Saëns' *Le Cygne* by the medical library
  (`research/keel-medical`, pull request 1369) or read from Benesh notation (pull request 1384). Only the movement crosses over, as a text
  file. Nothing of the medical body comes with it.
- **The dancer** is a `research/keel-athletes` person with a body and a face made from numbers. She is an invented adult and nobody's
  likeness, neither Anna Pavlova's nor any other dancer's. The close top and shorts everybody wears stay on under the costume.
- **The costume** is a stand-in of our own, in the manner of about 1905 to 1910. The fashion library will design the finished one.
- **The theatre** is the Regent in Melbourne as it was in 1929, before the fire of 1945, from `research/keel-twin` (`theatre_export`).
  It is read from tables beside the program. They are 44 MB and are not kept here. Without them the stage stands by itself.

## Running it

After `make native`, `research/keel-swan/draft.sh film` builds the film program through C, which is the quicker one to run. In a folder
that holds the movement as `dance.txt`, and the theatre's `regent-*.csv` if you have them:

    film FROM TO EVERY SAMPLES WIDE COARSE SHOT FACE        for example: film 0 4336 2 10 640 1500 0 12

It writes one picture for each moment, 25 to the second. The dancer takes two minutes to make the first time. She is then kept in
`kept-dancer.txt`, which takes about ten seconds to read; delete it when the code that makes her changes.

## The movement file

`lib/placed.cap` has the format: 81 whole numbers a line, the same for any body. A foot that is down is put where the file says, and the legs
are bent to reach it from the hips. A knee that is on the floor sets the height of the hips. So a body of other lengths neither slides nor sinks.

## What is measured

`check.sh` measures two pieces of the dance in `sample/`. Run over the whole 173.5 seconds, the same program found (25 December 2026):

| What | Found | Allowed |
|---|---|---|
| A foot that stays down, how far it slides between pictures | 0.1 mm | 3 mm |
| A foot that is down, how far from its mark | 0.4 mm | 8 mm |
| Lowest knee or toe, under the floor | 11.5 mm | 15 mm |
| The skirt's nearest to a leg or an arm | 9 mm outside | 0 |

The skirt is measured against the bars it is kept off, which stand for her limbs and are a little stouter, and not against her skin. The
hands against the bodice, the feathers, and one limb against another are not measured.

## What is set by eye

The skirt's stiffness, every colour, how rough and shiny each stuff is, the lamps, the haze and the camera.

## What is not right yet

- The feathers at her ears look stuck on, and her hairline is ragged.
- The toe of a foot sliding back into the kneel dips up to 11.5 mm into the floor.
- Skin in half shadow is grainy when few samples are taken.
- The house shows a grain of bright dots, for its lamps are taken in groups.
- Her face does not act, her eyes do not follow anything, and she does not breathe.
- It is not photorealistic.
