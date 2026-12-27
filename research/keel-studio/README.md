# Keel studio

A ballet studio with a mirror and a barre, five adult dancers doing their exercises, and a pianist at a grand piano whose hands play what is heard.

- **The room** (`lib/studio.cap`) is twelve metres by eight, with a sprung maple floor, tall windows, five panes of mirror and a beech barre. The mirror is a
  mirror: a ray goes on from it, and the light it throws back into the room is there too (`lib/daylight.cap`).
- **The light** comes from the four windows along the side. The two in the end wall, which the class at the barre faces, have thin blinds down: with
  them full on, a face had no shade in it and so no nose.
- **The people** are the shared ones: bodies, heads and faces, hair, hands and skin come from `research/keel-athletes`, `keel-visage`, `keel-hair` and
  `keel-hands`, so that what is mended there is mended here at the next merge. Each is given a build, a number and the place or two places their family comes
  from, and the shared `person_from` and `person_of_both` choose face, skin, hair and eyes that belong together; none of those is set by hand here. Only what a ballet class needs is added, in
  `lib/performer.cap`: what they wear, how it lies on them (`lib/clinging.cap`), and legs that turn out from the hip (`lib/turnout.cap`). What
  any dancer needs who is made once and then carried by their bones is `keel-swan`'s `lib/carried.cap`. All six are invented adults and nobody's likeness. There is no body under the clothes at all: skin ends a finger's breadth inside each edge.
- **What they wear**: the leotards, T-shirts and leg warmers of `research/keel-wardrobe`, cut and sewn to each dancer and then carried on the body as skin is (`lib/garments.cap`), so that what is made
  better there is better here. Ours (`lib/studiocloth.cap`) are tights and slippers dyed to match whoever wears them, their colour worked out from the wearer's own melanin by the shared table of skin (`MATCHED` in a cast; a colour may be given instead), the pianist's and the teacher's jersey and trousers,
  and slippers (keel-wardrobe's `lib/ballet_slipper.cap`, for any foot) grown from the foot itself, 1 to 3 mm outside it: thin leather or canvas, a split sole of two suede patches, the cloth
  gathered into pleats round them, seams, and a casing with its drawstring. The knit's sizes are a real one's; how it takes the light is judged by eye.
- **The class** (`lib/barre.cap`) is sixteen bars of a slow three: demi-pliés with a rise, a grand plié, battements tendus and a développé. Each dancer has their own
  turnout, depth, height of leg and lateness. Every line of movement is a smooth curve, so a jolt cannot be written, and a movement fills the music it is given instead of arriving and waiting.
- **The feet** (`lib/sole.cap`) press into the floor and through it. A leg that slides out stays straight, and how far out it is says how far its foot has had to point: the heel leaves first, then the ball,
  and the toes straighten last, until only their tips touch; it closes by the same way. The foot bends between its own bones as well as at the ankle, and the slipper with it. A dancer's foot is long and low, so the shared foot is brought to that shape with everything on it (`long_and_low`), its sizes by eye. The weight goes over
  the other foot first, and comes part of the way back at each closing. `plie_and_tendu` in `lib/barre.cap` is these two exercises by themselves, sixteen bars, which `rehearsal` draws.
- **On the floor** the same dancers do the class again away from the barre (`floor_class`, shots 8 and 9): both arms go through their positions, and the hips go
  over the foot that is stood on before the other leaves the floor. The barre is no longer there to hold anybody up, so where the weight is gets worked out from the body.
- **The teacher** (`lib/teacher.cap`, `draft.sh lesson`) walks along the barre, or in front of the class on the floor, with the feet of
  `keel-athletes/lib/footwork.cap`, marks an arm with the class and names each step a beat and a half before it. She is not in the film.
- **The music** (`lib/minuet.cap`) is the first half of Petzold's Minuet in G from the Anna Magdalena Bach notebook of 1725, a fifth lower, in C. The two hands
  of `research/keel-hands` learnt it by practice. `programs/record` writes down where every joint and key was, and the pianist here (`lib/pianist.cap`) is put
  round those hands. What is in `sample/minuet.txt` now was played again by the hands thread, with joined notes and the pedal; it begins 1.4 s in.
- **The sound** (`programs/minuet_sound.cap`) is worked out from the piano's strings, hammers and board and the walls of this room. There is no recording.
- **Her voice** (`lib/voice.cap`) is worked out too: air from the lungs, folds that open and shut, a throat and mouth shaped for each French
  vowel, and a nose. It has no recording and is nobody's voice. `lib/calls.cap` says what she calls and when; `sound.sh HANDS SOUND barre` (or
  `floor`) puts it over the piano, in the room: she is heard from a metre in front of her, the piano from beside the class, and the pianist strikes the keys more softly while she calls.

## Running it

After `make native`, `./draft.sh NAME` builds one of the programs through C into `build/`. `./check.sh` builds them all and
measures how one dancer moves.

    scene SHOT FROM STEP COUNT SAMPLES WIDE COARSE WHO       the class at some moments      scene 0 14000 40 1 8 960 1500 63
    pose WHO MS VIEW SAMPLES WIDE COARSE STEP COUNT WHICH    one of them in the studio      pose 3 14000 0 8 400 1500 0 1 0
    cloth WHO TURN VIEW SAMPLES WIDE COARSE                  what one of them wears         cloth 0 30 3 16 900 1500
    slippers WHO TURN VIEW SAMPLES WIDE                      the slippers alone, quickly
    casting WHO FROM TO                                      the hair, eyes and skin that go with some numbers
    within WHO COARSE FROM TO FLOOR                          how far each joint goes, beside what the shared limits allow
    motion WHO COARSE FROM TO WHICH                          where every joint is, for motion.py: 0 the class at the barre, 1 on the floor, 2 plies and tendus
    steps WHO COARSE FROM TO EVERY WHICH                     knees, ankles, arches, toes and weight, for steps.py
    girths WHO COARSE FIRST                                  how big round and across somebody is, for girths.py
    rehearsal WHO FROM TO SAMPLES WIDE COARSE                one of them alone, doing plies and tendus, 25 pictures a second
    lesson VIEW FROM STEP COUNT SAMPLES WIDE COARSE          the teacher; 10 more on VIEW for the class on the floor
    say NUMBER BEAT HZ                                       one of the teacher's calls, as samples
    led FROM STEP COUNT SAMPLES WIDE COARSE                  the teacher in front of the class on the floor, without the piano
    heads WHO NUMBER                                         the face a number gives somebody, down to the neck, to choose by
    film FROM TO SAMPLES WIDE COARSE                         sixteen seconds of it, 25 pictures a second

They want `sample/minuet.txt` beside them as `minuet.txt`. `make WHO 1500` makes each person, in about six minutes and
6 GB of memory, and keeps them in `kept-N.txt` and `kept-N-more.txt`, which the others read; make them again when the code that makes them changes.

`practise` and `record` need the hands library as it is on #1312, and `sound.sh` that and the sound library of #1247.

## What is measured

`./check.sh` measures one dancer; these are all five, 50 times a second through the class (27 December 2026), at the barre and on the floor.
The teacher's voice: a small speech recogniser (PocketSphinx, English sounds), choosing among 25 ballet terms, gets all 19 calls right in the finished sound of both classes, with
the room's echo and the piano. It got 1 of 19 when she was heard from across the room over the piano at its usual strength. The voice was tuned with this same recogniser, so it is no fresh
test, and it says nothing of whether she sounds natural. How her loudness is shared out from 500 to 8000 Hz is within 2 dB of what was measured of six women (Hopkins, Graetzer and Seiffert, 2026).
The room's echo dies away in about 0.5 s; school acoustics guidance (batod.org.uk, Acoustic Toolkit, Appendix B) allows a dance studio 1.2 s, so a real one may ring longer.

The teacher's flat feet move 1.3 mm or less in 40 ms, 95 times in 100, and 10 mm at the worst, as one lands in a turn.

How they move, beside what was measured of dancers (`steps`, 27 December 2026, all five doing pliés and tendus):

| What | Found | Measured of dancers |
|---|---|---|
| Ankle at the end of a tendu, down from square to the shin | 58°, and 24° more through the arch | 57.6° at the ankle on pointe, the ankle being some 70% of all of it (Russell and others 2011, by X-ray) |
| Knee at the bottom of a grand plié | 125 to 130° | 135°, SD 4.6 ([PMC10893237](https://pmc.ncbi.nlm.nih.gov/articles/PMC10893237/)) |
| Ankle in a demi-plié, heels down | 28° from standing | 24.6°, SD 9.6, at the ankle joint alone (Russell) |
| Toes at the top of a rise | 62° | about 62 to 64° ([Aalborg](https://projekter.aau.dk/projekter/files/334639504/10203_Article.pdf)) |
| Knees while the leg is out | straight, within 1° of how they stand | taught so |
| The fastest a heel goes in a tendu, and toes | 0.5 and 0.65 m/s | not found |
| The first dancer's hips, 1665 mm and 52 kg, over tights and leotard | 861 mm round | 839, SD 19, ten women of the Cuban National Ballet |

What was measured of the class, 50 times a second. The rows about feet and arms are of all five dancers as they are now (27 December 2026); the shake and the sudden changes of speed are of the class before the feet were made again:

| What | Found |
|---|---|
| Notes of the minuet struck by the simulated hands | all 101, with the opening chord; the right hand touches 2 keys it should not |
| A foot on the floor, how far it is off it or in it | 0.2 mm |
| Wrist, knee and ankle, shake faster than 5 a second | under 1 mm |
| The most sudden change of speed of any joint | 23 m/s², an ankle as a leg unfolds |
| The working arm, how near either leg | 154 mm clear in pliés and tendus, 156 mm at the barre, 64 mm on the floor |
| The working foot, how near the leg stood on, as it is drawn up it | 1 mm clear at the nearest |

## What is wrong

Worst first, as we see it:

- From behind the barre a man's buttock stands out as a round knob, with too sharp a step into the thigh.
- Tights have no seams or hems. They and leotards fold where a joint closes (keel-athletes' `lib/creases.cap`).
- Faces are still. A forehead is often too tall and lips too pointed; both are the shared face's, and will follow it.
- Thighs are rounder on the outside than a dancer's, the men's most of all, and meet the knee too suddenly.
- Hair drawn back for a bun looks like a cap from in front.
- They have been held beside film of one real company's morning class by eye only, which showed the bent standing knees and thick feet mended since.
- One note of the left hand is missed, and its first chord is played as a single note: chords are what the hands do least well.
- The faces and hair are as good as the shared ones are, and will follow them.
- Nobody wears a skirt, loose trousers or pointe shoes. Cloth lies on the body and does not swing.
- The pianist reads, breathes and plays, but does not pedal.
- With both arms forward the pianist's muscle from neck to shoulder bunches into a hump, and the jersey breaks over it. It is the shared body's; the film's
  second shot looks at the hands.
- A leotard is pinched into a point at the hip when a leg goes much above it, so nobody lifts a leg that high.
- The teacher's voice has only been measured, not judged by ear. How loud she is beside the piano, how much of her the walls get, and how long her consonants last are assumed.
- A leotard's straps go as one with their turned edges and lie on a lifted shoulder (`sewn_as_one` in `lib/clinging.cap`), but their edges are still a little rough at its very top. When an arm comes forward (the grand plié), a narrow strap folds into a small knot where it meets the front.
- `within` finds parts of a body up to 12 mm inside each other, past the flesh that gives, where thighs and calves are pressed together in fifth position. It also puts the first dancer's thigh past its limit forward (176 degrees)
  when it is lifted high to the side; forward means little for a leg out there, and every other joint of all five stays within its limits.
- The knee of a bent leg is a little too square under tights.
- A slight corner is left on the outside of the hip in a deep plié, where `filled_out` in `lib/clinging.cap` fills what the bones alone leave as a step.
