# keel-livedance: the dancer of The Dying Swan, drawn as she dances

`keel-swan` draws its dancer by following light, picture by picture: about 22 hours for the 173.5 seconds of the dance on a cloud machine's processor. This folder draws the same dancer, the same dance and the same stage in a web page,
on a computer's graphics chip, and lets anybody type a Benesh score for her to dance.

Nothing about her is made here. Her body, clothes, stage and the way she moves are `keel-swan`'s, her people come from `keel-athletes`, and scores are read by `keel-stave`. If one of those changes, bake again and she changes too.

## How it works

1. **Bake, once** (`programs/bake.cap`, `programs/plan.cap`, about 3 minutes). Writes down the dancer at rest, how each corner of her looks, what her breath, muscles and face change, and the stage.
2. **Pack, once** (`web/pack.py`, about 40 seconds). Turns that into numbers a graphics chip reads. Only corners that are drawn are kept: 147,437, within 0.1 mm of the whole. The skin at her shoulders is drawn smooth by 140 passes in the
   film; each corner's place after them is a sum over her bones whose terms never change, so they are worked out here and the page does it in one step.
3. **Every picture.** Capstan, compiled to WebAssembly (`programs/live_web.cap`), works out where her bones are, her face and her skirt. The chip (`web/shaders.js`, WebGPU) then moves her skin, draws eight shadows, passes light from one part of her to
   another, lights net and feathers corner by corner, and draws the picture.
4. **Shoulder blades** (`web/blades.py`, `web/blades.js`). `keel-swan`'s `lib/blade` raises her skin by a height that changes as a blade slides. That is packed as 20 fixed shapes a side, and each picture finds how much of each from the blade's height at
   60 places: within 0.22 mm for 99 corners in 100. **Creases** at a bent knee, hip or elbow are among what gives, and the coarser cuts of her skin keep the corners that anything there moves; without that the knees had jagged steps.
5. **Paint.** Lips and the black round her eyes are laid on dot by dot, as the film does. Laid on at the corners they had ragged edges.

`programs/score_web.cap` is `keel-stave`'s own reader for the page. A fault in a score is told by its line, in the reader's words.

## Use

    web/build.sh                                  # dance.wasm and score.wasm, into build/page
    ./draft.sh bake; ./draft.sh plan              # then run both in a folder holding dance.txt: bake MS FACE COARSE
    python3 -I web/pack.py FOLDER OUT             # what the page needs
    ./draft.sh readied                            # another movement for the dancer already packed: 6 seconds
    node web/snap.mjs OUT SCRIPT.js PICTURES      # runs the page in a browser without a screen

## Checks

- `web/check.py FOLDER posed.bin` holds the skin the chip moved against Capstan's own. On 27 December, at 20 s: half of her corners within 0.04 mm and all but one in a hundred within 0.1 mm, except neck and shoulders (0.5 mm for half of them, 2 mm at most, with both arms up) and the bodice's edge at the armpit (2 mm at most). At 165 s net and feathers are within 0.4 mm for 99 in 100.
- **What a raised arm lets go** (keel-swan's `lib/supple`) is a sum over her bones too, so much of it as the arm is raised: `web/pack.py` keeps its terms for a second and a third set of her bones, and the page fills those with her bones times how far each arm is up. A breath or a blade is not drawn smooth that second time, which is the 2 mm.
- `programs/rules.cap [mend]` counts joints past their limits, limbs in each other and sudden changes, as written or as the page draws it. The Dying Swan, 8,676 moments: none with a limb in another.
- `programs/through.cap` counts limbs through the skirt's sheet, its layers and its feathers.
- Light, held against the film's own frames at 960 by 540: 2.8 apart of 255 standing at 20 s, 8.3 folded at 165 s, where the wet floor mirrors her more strongly than the film's does. The lamps are copied by hand from keel-swan's `moonlit`: look at every one of them when that changes.

## What is wrong

- **In the last fold her chest goes into the skirt**, from 160.6 s to the end: bodice, its top and its satin edge, in 65 of 867 pictures, five a second over the whole dance, counted on 27 December on the skin that is drawn. The net is laid on hips and chest too since keel-swan's `trunk_of`, and still lies up to 28 mm behind the bodice there. It is the same in keel-swan's own numbers. Her legs touch the net in one picture (56 before). Her hands and forearms touch feathers or net in 25 pictures, where they rest on the skirt: 3.6 to 7.0 s, 41.8 to 42.8 s and 151.0 s. That makes 90 pictures.
- **A thin line shows across the front of her neck** when she looks up, as at 70 s, where the skin of her head and of her chest meet. It is in keel-swan's own numbers.
- **In typed scores** her low arms are laid over the skirt when a score is read (`keel-swan`'s `lib/low_arms.cap`), and arms over her head are opened (`lib/high_arms.cap`), about 2 ms for each moment of the dance. The count that follows is from before the arms were opened. Over thirteen scores, 2,232 pictures at five a second, hands are in the net in 8, all in the deep bend of `plies` at 22 s, and a leg in 4.
- A leg lifted high tips the whole skirt, as a stiff tutu does: 26 to 41 cm up at the hem on that side, and up to 11 cm down on the other.
- **Her feet pass through each other** in some small steps of typed scores: `getting-about`, 30 of 951 moments.
- Her skin was made before the shared hand's tearing between spread fingers was mended.
- Against the film: feathers are crisper, lashes heavier, the black at the corner of her eyes broken in places, and the edge of her can show a thin dark line. Light passes between parts of her by some 6,000 places and not everywhere.
- A typed score is kept to what a body can do (`keel-athletes`' `lib/recording.cap`, then `lib/limits.cap` at each step), so no limb goes through another by more than 12 mm. Where a score sends one foot through the other leg, as `getting-about` does, the leg is moved aside in one step, and that shows as a jerk of up to 28 cm. The score reader has to choose another way for the foot.
- Speed: 113.6 ms a picture on a MacBook Pro with an Apple chip at 1496 by 1104 on 26 December, before most of the work above. Not measured there since.
- The page needs WebGPU: recent Chrome, Edge or Safari.

She is an invented adult and nobody's likeness. She wears a close top and shorts under the costume. The music is made from physics (`#1369`), with no recording.

## The class at the barre

`class/` draws keel-studio's class the same way: five dancers, the pianist, the room and its mirror. The movement, people, room and music are keel-studio's.

- **What Capstan works out beforehand.** `class_told` writes where every bone of a person is, 25 times a second through the 28.8 seconds; `class_room` writes the room and works out its light, which never changes.
  `class/web/dancer.py` and `room.py` pack them, 7 MB a person and 2 MB for the room.
- **Which corners are kept.** Skin and cloth are thinned to within 0.2, 0.6 and 3 mm, at rest and in the five moments of the class when a thing is bent most differently, so that knuckles and elbows keep the corners they need. A corner of bare skin faces
  the way that all those it stands for do on average, and turns with its bones.
- **What the graphics chip does.** It carries skin and clothes by the bones, throws shadows from the six windows and from the same six in the mirror, passes light from one part of a body to another, and draws the room twice, once behind the glass.
- **Use.** `class/draft.sh class_told`, then in a folder with keel-studio's kept people `class_told WHO 40 26000` and `dancer.py FOLDER WHO OUT`, with a last number such as 1.2 for whoever comes to more than 65,535 corners. Serve `class/web`'s `index.html`, `page.js`, `class.js` and `light.js` beside what was packed and `minuet.mp3` (keel-studio's `sound.sh`).
- **How close cloth is carried.** Cloth lies on the body, is evened, and sewn sheets go as one (keel-studio's `lib/clinging`); a slipper's opening goes with the foot by its drawstring; folds are put on last. All of that is a sum over bones.
  What the threads of a thin strap hold back isn't: that is worked out through the whole class, and kept as eight shapes and how much there is of each.
  So is what fills the hollow at the outer hip, as twelve shapes of the body itself. Tights and slippers have the colour of their wearer's own skin, as keel-studio gives them.
- **Checked** (27 December 2026, people number 3). At 26.0 seconds the first dancer's corners are 0.02 to 0.08 mm from Capstan's own on average before they are thinned, and 1.7 mm at most; her straps are within 0.3 mm. The pianist's are within 0.3 mm.
  The garment worn underneath is drawn in 6 mm on purpose, so that it can't show through, and is left out where it lies 14 mm and more inside the other's edges. One picture was held beside the film's by eye.
- **Movement between the poses.** The page draws a smooth curve through the 25 poses a second. Held against poses worked out 50 times a second, a standing foot is off by 0.006 mm on average and 0.4 mm at most.
  The dance keeps its own clock and leans toward the music's, which moves in steps of about 23 ms.
- **Feet and eyes.** The front of a foot has two bones for its arch and four for its toes, each going some of the way, and the toes follow the arch (keel-studio's `lib/sole`). With the arch bent 22 degrees and the toes 61, every corner of a slipper is within 0.6 mm of Capstan's own,
  and all through the class the first dancer's sole stays within 0.1 mm of the floor it stands on. The eyes are two bones that turn with the gaze.
- **Cloth.** Leotards and tights show their knit, the streaks of uneven yarn and their bound and stitched edges, each only as far off as it could be seen. The four knits of keel-wardrobe's `lib/stretch` are drawn too, with their hems, waistbands and seams.
- **Speed** (27 December 2026, a MacBook, before the last round of speed work). 23.8 ms a picture at 1920 x 1080, 42 a second, 16.6 ms of it for the picture itself.
  Since then the mirror is drawn only where the glass is seen, far-off people have fewer and broader hairs, and each picture works out every other window. How much that saves is not measured yet.
- **What is wrong.** The first dancer's working leg jumps between 25.2 and 25.6 seconds, and again at 26.4, in keel-studio's own movement. The shared hand tears a little at the base of a spread thumb. The lid of the piano reflects the room from its middle and not from where the lid is.
  Against the film: at most 5,000 hairs a head, about an eighth of the corners, no pores, and light worked out at corners.
