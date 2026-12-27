# Keel swan

A ballerina who dances *The Dying Swan* on a stage: the dancer, her costume, the scenery, the stage light and the film. An early version.

- **The dance** is Fokine's 53 movements, from his own account of 1925, set to Saint-Saëns' *Le Cygne* by the medical library
  (`research/keel-medical`, pull request 1369) or read from Benesh notation (pull request 1384). Only the movement crosses over, as a text
  file. Nothing of the medical body comes with it.
- **The dancer** is a `research/keel-athletes` person with a body and a face made from numbers. She is an invented adult and nobody's
  likeness, neither Anna Pavlova's nor any other dancer's. The close top and shorts everybody wears stay on under the costume.
- **The costume** is Keel's own, in the manner of about 1905 to 1910, to a design written by the fashion library: an ivory bodice in ten
  panels with piping and two rows of small feathers at its edge, a skirt of net and feathers, and a feathered band over the crown.
- **Her face** acts (`lib/acting.cap`, `lib/moods.cap`): lids, brows, mouth and jaw move, her eyes rest on her hands, the floor or the house
  and shift between them with a blink, and she breathes. All of it is worked out from the movement file.
- **The theatre** is the Regent in Melbourne as it was in 1929, before the fire of 1945, from `research/keel-twin` (`theatre_export`).
  It is read from tables beside the program. They are 44 MB and are not kept here. Without them the stage stands by itself.

- **Her build** is the shared `dancer_of` of keel-athletes, a ballet dancer's and not an athlete's. It is held against tapes of
  professionals, not against any one dancer: ten women of the Cuban National Ballet ([Apunts 13135384](https://www.apunts.org/en-download-pdf-13135384)) and
  thirty of the Croatian ([Hrčak 44645](https://hrcak.srce.hr/file/44645)). She is 81 cm round the chest where they have 76.7, 60 round the waist (60.7),
  87 round the hips (83.9), 49 round the thigh (48.1) and 33.8 round the calf (33.6 and 34.2), which bunches to 35.1 on her toes.
- **Her proportions in the costume** were set by watching the Royal Ballet's and the Dutch National Ballet's *Dying Swan* (26 December 2026, by eye, nothing of them kept):
  the skirt is sewn just under the waist and falls as a bell to 55 hundredths of her height, long feathers cover four fifths of it, and net shows at the hem.
- **Her pointe shoes** (`lib/pointe.cap` of keel-wardrobe) are made on a last measured off shops' photographs of shoes with nobody in them (Bloch and Limbers, 26 December 2026; looked at, none kept):
  a flat platform, a box that widens to the ball, straight sides, a curved edge bound in twill, a leather sole that is scored and stitched, side seams, a lining and an insole. `programs/shoes`
  draws a pair by themselves, to be held beside such photographs, and the same shoes on her feet. Two ribbons cross over the instep and go round the ankle. Foot, shoe and ribbons share one arch, so that nothing comes through, and it goes down under her when she stands on the whole foot (`arch_lies`). In every picture the ribbons lie on her tights (`rides_on`), and the tights are drawn smooth at a bent ankle and behind a bent knee (`supple_hose`). Shin and foot part at the joint in front and above the
  shoe's edge behind, for tights and ribbons alike (`held_in`).
- **Her skirt is a disc.** A real one is ten or twelve layers of net tacked together, so it bounces and tips as one. What a thigh lifts on one side goes down on the other
  (`leans` in keel-wardrobe's `lib/tutu.cap`), and with nothing against it it lies level round her hips and trembles. It is not blown up like a loose skirt.
- **Her feathers** lie along the skirt and take its curve, and their loose ends lag about a twenty-fifth of a second behind it.
- **She moves without jerks** (`Dance.on` in `lib/placed.cap`). The feet, the hips and every turn are carried from one state to the next; the file says how.
- **Her movement lives** (`lib/alive.cap`, `programs/enliven`). Six professionals dancing this solo were watched beside ours (the Swans for Relief film of 2020,
  <https://vimeo.com/418674679>; nothing of it kept or traced). In a wing beat their hand comes last, hanging as the arm rises and left up behind as it sinks. Ours went ahead of the arm.
  Now it follows about a quarter of a second behind, one arm is never quite like the other, the trunk leans and the head goes after it, and the hips give with each step. What goes
  first and what follows is as watched; how far is ours, by eye. After `enliven` run `mend`.
- **Her arms over her head are an open round** (`lib/high_arms.cap`). The dance as written had her palms lying on her crown for some fifteen seconds, with her elbows folded past a right angle. Wherever both hands are
  over her head they now go up 16 cm along it, and each elbow opens to about sixty degrees. `enliven` does it, and `enliven arms` does only that. Run `mend` after it.
- **She is painted for the stage** (`lib/greasepaint.cap`): lined eyes, long lashes, shaded lids, rose lips with a dark line where they meet. Her lips part a little as she breathes in, more the more tired she is (`lib/moods.cap`). A follow spot, a broad fill and the footlights a house of 1929 had light her.
- **Her skin is whole** (`lib/whole.cap`). The shared mould leaves out a patch here and there where two of its blocks meet in a groove, and 137 such pinholes stood on her face as black specks. They are filled
  when she is made, and the finer front of her face has a hem under the rest, so that no slit shows under her jaw.
- **Her eyes** have whites as light as real ones and a film of tears broad enough for a lamp to be seen in it (`moist_eye` in `lib/limelight.cap`).
- **Her bodice** holds her ribs in by up to 10 mm a side under the arms (`laced`), and is satin in ten panels, with a bone in a narrow channel over each seam, sewn down along both sides, and small folds between the bones at the waist (`bodice_look` in `lib/stagecloth.cap`).
  Which way a cloth's threads run (`up_the_cloth_` in `lib/limelight.cap`) used to come out as nothing on small triangles, so neither her shoes nor her ribbons shone along their weave; now they do.
- **Her skin in the shade** is lit only by what comes off other things, and few rays find it. Each choice a ray makes (which lamp to ask, which way to go on) takes the rays in an order of its own
  (`chance` in `lib/limelight.cap`, after Laine and Karras 2011). In one order for all, a dot missed with every ray what the next dot found, and shade looked like dirt however many rays there were.
- **Nothing of hers goes through anything else of hers.** `programs/mend` reads a dance, measures every limb against every other by her own shape (`lib/apart_from.cap`: nine places along each limb and
  sixteen ways round), and moves arms, hands and feet apart, begun half a second before and let go after, with every foot still planted. Low arms are held round, over the skirt. The skirt itself lies over her
  legs and under her arms (`lib/cloth_limbs` of keel-athletes). `programs/crossings` lists what is left.
  `lib/low_arms.cap`, from the live dancer, does only the arms over the skirt, quickly enough for a score that has just been typed.
- **Her shoulders and the crooks of her arms** (`lib/supple.cap`): she is made with her arms straight out, half way between the lowest and the highest a dance takes them,
  and the skin about them is drawn smooth in each new pose and given back what that smoothing took away ("delta mush", after Mancewicz and
  others 2014). Marks and pores are looked up where they were when she was made, so they do not slide as she moves.
  Over a raised arm what was put back is crowded together and would fold through itself, so there the skin is let go a little more, but not where another piece of it begins.
  Over a raised shoulder the skin faces as it now lies and not as it was carried, for where it folded on the way that showed as furrows down her chest; and her collarbones, which the smoothing
  takes away, are raised again where the shared body has them in the new pose (`collarbones`).
- **Where her skins meet** (`lib/welded.cap`): the front of her face, the rest of her head and her chest are three skins cut to meet, and with her head thrown back they came
  apart, in a line round the bottom of her neck and a slit under each side of her jaw. Each place on a cut edge now remembers where on the other skin it lay, and goes back there.

## Running it

After `make native`, `research/keel-swan/draft.sh film` builds the film program through C, which is the quicker one to run. In a folder
that holds the movement as `dance.txt`, and the theatre's `regent-*.csv` if you have them:

    make FACE COARSE                                        for example: make 40 1500
    film FROM TO EVERY SAMPLES WIDE COARSE SHOT FACE        for example: film 0 8674 2 10 640 1500 0 40

`make` makes the dancer, in about six minutes, and keeps her in `kept-dancer.txt` and `kept-dancer-2.txt` (415 MB); run it again when the code that makes her changes. With `fit` after its
numbers it makes only her costume again, in seconds. `film` reads her in about fifteen seconds and writes one picture for each moment, 50 to the second. The two are apart because together they are over the compiler's limit on size.
`look` draws her by herself in one pose. `draft.sh faces` draws her face near, doing one thing after another, and `draft.sh heads` a head alone in two minutes.
`draft.sh enliven` builds the program that gives a dance what a body does of itself: it reads `dance.txt` and writes `alive.txt`, in a second.
`draft.sh mend` builds the program that takes her limbs out of each other: `mend 34` reads `dance.txt` and writes `mended.txt`, in about four minutes for the whole dance.
`draft.sh hems` tells how deep the drawn net and feathers are in her limbs, and not only the sheet they hang from.
`draft.sh knees` tells how far her knees bend and straighten in the dance.

`check.sh` builds everything with the native compiler. With the shared people whole, her programs are over its limit on size, so `trim.py` first copies the files without what a program never uses.

## The movement file

`lib/placed.cap` has the format: 81 whole numbers a line, the same for any body. A foot that is down is put where the file says, and the legs
are bent to reach it from the hips. A knee that is on the floor sets the height of the hips. So a body of other lengths neither slides nor sinks.

## What is measured

`check.sh` measures two pieces of the dance in `sample/`, taken from the mended movement. Run over the whole 173.5 seconds, the same program found (27 December 2026, on the medical library's movement after `enliven` and `mend`):

| What | Found | Allowed |
|---|---|---|
| A foot that stays down, how far it slides between pictures | 1.1 mm | 3 mm |
| A foot that is down, how far from its mark | 1.3 mm | 8 mm |
| Lowest knee or toe, under the floor | 0 mm | 3 mm |
| The most sudden change of speed in 20 ms: hips, head, hands | 1.1, 1.2 and 3.3 mm each 20 ms | 4, 6 and 15 |
| The skirt's nearest to a leg or an arm | 14 mm outside | 0 |
| The farthest any point of the skirt goes in 20 ms; 770 mm before 27 December, when her legs flung it | 51 mm | 80 mm |
| How far the hem rises above where it rests, with her legs down and her arms clear of it | 28 mm | 45 mm |
| Moments when a thigh lifts one side of the skirt in which the far side goes down | all of 2,756 | four in five |
| The deepest any limb is in another, which is two shoes for 40 ms; 80 mm, and 403 places, before `mend` | 13 mm | 20 mm |
| Her eyes, how far from straight ahead | 28 degrees | 28 degrees |
| Pictures in which her eyes are at rest | 92 of 100 | over 50 |
| Her lids and breath at the end | shut, none | shut, none |

On pointe her knees are within 5 degrees of straight a third of the time, and within 10 degrees nearly two thirds; before, the legs were never let out to their full length, and
no knee came nearer than 5 degrees. A dancer locks the leg she stands on, so this is still too seldom.

The same measure gave 31, 72 and 72 mm before (26 December). Two things were ours: a foot in the air and a foot on the floor were worked out in two ways that did not
meet, which threw a knee up to 12 cm at each small step, and a waist that turned the long way round when she faced away. Knees and feet are told by `checks` and not judged, because
a foot takes the floor and leaves it seven times a second. A knee that rises from the floor swings from one side of the leg to the other; the hips are
held a few millimetres higher then, so that it has room to.

The skirt is measured against the bars it is kept off, which stand for her limbs and are a little stouter, and not against her skin. The
hands against the bodice and the feathers are not measured.

## What is set by eye

The skirt's stiffness, how much she feels and when, how long she looks at anything, how deep she breathes, every colour, how rough and shiny each stuff is, the lamps, the haze and the camera.

## What is not right yet

- A little speckle is left on her skin where it lies in half shadow.
- The folds of her tights at a bent knee are set by eye. Nothing folds in the bodice, which is boned.
- Her armpits are lumpy when her arms hang.
- The house shows a grain of bright dots, for its lamps are taken in groups.
- What her eyes do is a rule of ours and nobody's study of a dancer. 
- The seams of the bodice do not end in points and it has no hooks.
- No knot or elastic is made for her ribbons: their ends are tucked in.
- Her skin is not yet a photograph's. In the shade of her skirt her tights are grainy.
- The satin of her shoes has folds and shines along its warp, but wears no creases that come and go as she rises.
- It is not photorealistic.
