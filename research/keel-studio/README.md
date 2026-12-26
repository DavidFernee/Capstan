# Keel studio

A ballet studio with a mirror and a barre, five adult dancers doing their exercises, and a pianist at a grand piano whose hands play what is heard.

- **The room** (`lib/studio.cap`) is twelve metres by eight, with a sprung maple floor, tall windows, five panes of mirror and a beech barre. The mirror is a
  mirror: a ray goes on from it, and the light it throws back into the room is there too (`lib/daylight.cap`).
- **The people** are the shared ones: bodies, heads and faces, hair, hands and skin come from `research/keel-athletes`, `keel-visage`, `keel-hair` and
  `keel-hands`, so that what is mended there is mended here at the next merge. Each is given a build, a number and the place or two places their family comes
  from, and the shared `person_from` and `person_of_both` choose face, skin, hair and eyes that belong together; none of those is set by hand here. Only what a ballet class needs is added, in
  `lib/performer.cap`: what they wear, how it lies on them (`lib/clinging.cap`), and legs that turn out from the hip (`lib/turnout.cap`). What
  any dancer needs who is made once and then carried by their bones is `keel-swan`'s `lib/carried.cap`. All six are invented adults and nobody's likeness. There is no body under the clothes at all: skin ends a finger's breadth inside each edge.
- **What they wear** (`lib/studiocloth.cap`): leotards of a warp knit with bound edges, tights so fine that skin shows through where one looks straight at them,
  and slippers (`lib/slipper.cap`) grown from the foot itself, 1 to 3 mm outside it: thin leather or canvas, a split sole of two suede patches, the cloth
  gathered into pleats round them, seams, and a casing with its drawstring. The knit's sizes are a real one's; how it takes the light is judged by eye.
- **The class** (`lib/barre.cap`) is sixteen bars of a slow three: demi-pliés with a rise, a grand plié, battements tendus and a développé. Each dancer has their own
  turnout, depth, height of leg and lateness. Every line of movement is a smooth curve, so a jolt cannot be written.
- **On the floor** the same dancers do the class again away from the barre (`floor_class`, shots 8 and 9): both arms go through their positions, and the hips go
  over the foot that is stood on before the other leaves the floor. The barre is no longer there to hold anybody up, so where the weight is gets worked out from the body.
- **The teacher** (`lib/teacher.cap`, `draft.sh lesson`) walks along the barre, or in front of the class on the floor, with the feet of
  `keel-athletes/lib/footwork.cap`, marks an arm with the class and names each step a beat and a half before it. She is not in the film.
- **The music** (`lib/minuet.cap`) is the first half of Petzold's Minuet in G from the Anna Magdalena Bach notebook of 1725, a fifth lower, in C. The two hands
  of `research/keel-hands` learnt it by practice. `programs/record` writes down where every joint and key was, and the pianist here (`lib/pianist.cap`) is put
  round those hands.
- **The sound** (`programs/minuet_sound.cap`) is worked out from the piano's strings, hammers and board and the walls of this room. There is no recording.
- **Her voice** (`lib/voice.cap`) is worked out too: air from the lungs, folds that open and shut, a throat and mouth shaped for each French
  vowel, and a nose. It has no recording and is nobody's voice. `lib/calls.cap` says what she calls and when; `sound.sh HANDS SOUND barre` (or
  `floor`) puts it over the piano, in the room: she is heard from a metre in front of her, the piano from beside the class, and the pianist strikes the keys more softly while she calls.

## Running it

After `make native`, `./draft.sh NAME` builds one of the programs through C into `build/`. `./check.sh` builds them all and
measures how one dancer moves.

    scene SHOT FROM STEP COUNT SAMPLES WIDE COARSE WHO       the class at some moments      scene 0 14000 40 1 8 960 1500 63
    pose WHO MS VIEW SAMPLES WIDE COARSE STEP COUNT          one of them in the studio      pose 3 14000 0 8 400 1500 0 1
    cloth WHO TURN VIEW SAMPLES WIDE COARSE                  what one of them wears         cloth 0 30 3 16 900 1500
    slippers WHO TURN VIEW SAMPLES WIDE                      the slippers alone, quickly
    casting WHO FROM TO                                      the hair, eyes and skin that go with some numbers
    within WHO COARSE FROM TO FLOOR                          how far each joint goes, beside what the shared limits allow
    motion WHO COARSE FROM TO FLOOR                          where every joint is, for motion.py
    lesson VIEW FROM STEP COUNT SAMPLES WIDE COARSE          the teacher; 10 more on VIEW for the class on the floor
    say NUMBER BEAT HZ                                       one of the teacher's calls, as samples
    led FROM STEP COUNT SAMPLES WIDE COARSE                  the teacher in front of the class on the floor, without the piano
    heads WHO NUMBER                                         the face a number gives somebody, down to the neck, to choose by
    film FROM TO SAMPLES WIDE COARSE                         sixteen seconds of it, 25 pictures a second

They want `sample/minuet.txt` beside them as `minuet.txt`. Each person takes two to four minutes to make the first time and is then kept in `kept-N.txt` and
`kept-N-more.txt`; delete those when the code that makes them changes. A whole class takes about 9 GB of memory.

`practise` and `record` need the hands library as it is on #1312, and `sound.sh` that and the sound library of #1247.

## What is measured

`./check.sh` measures one dancer; these are all five, 50 times a second through the class (27 December 2026), at the barre and on the floor.
The teacher's voice: a small speech recogniser (PocketSphinx, English sounds), choosing among 25 ballet terms, gets all 19 calls right in the finished sound of both classes, with
the room's echo and the piano. It got 1 of 19 when she was heard from across the room over the piano at its usual strength. The voice was tuned with this same recogniser, so it is no fresh
test, and it says nothing of whether she sounds natural. How her loudness is shared out from 500 to 8000 Hz is within 2 dB of what was measured of six women (Hopkins, Graetzer and Seiffert, 2026).
The room's echo dies away in about 0.5 s; school acoustics guidance (batod.org.uk, Acoustic Toolkit, Appendix B) allows a dance studio 1.2 s, so a real one may ring longer.

The teacher's flat feet move 1.3 mm or less in 40 ms, 95 times in 100, and 10 mm at the worst, as one lands in a turn.

| What | Found |
|---|---|
| Notes of the minuet struck by the simulated hands | 98 of 99, and no wrong key |
| A foot on the floor, how far it is off it or in it, all five dancers | 0.9 mm off at most, none in |
| Wrist, knee and ankle, shake faster than 5 a second | under 1 mm |
| The most sudden change of speed of any joint | 23 m/s², an ankle as a leg unfolds |
| The working arm, how near either leg | 84 mm clear at the barre, 52 mm on the floor |
| The working foot, how near the leg stood on, as it is drawn up it | touches, 1 mm in at most |

## What is wrong

- One note of the left hand is missed, and its first chord is played as a single note: chords are what the hands do least well.
- The faces and hair are as good as the shared ones are, and will follow them.
- Skirts, wraps and pointe shoes are not made. Cloth lies on the body and does not swing.
- The pianist reads, breathes and plays, but does not pedal.
- With both arms forward the pianist's muscle from neck to shoulder bunches into a hump, and the jersey breaks over it. It is the shared body's; the film's
  second shot looks at the hands.
- A leotard is pinched into a point at the hip when a leg goes much above it, so nobody lifts a leg that high.
- The teacher's voice has only been measured, not judged by ear. How loud she is beside the piano, how much of her the walls get, and how long her consonants last are assumed.
- A leotard's straps and a shirt's neckline are kinked at the collarbone while the arms hang down: the skin creases there and the cloth goes with it. Evening the cloth out over the skin, holding it to
  the chest, and evening its creases alone were each tried and looked no better.
- `within` finds parts of a body up to 12 mm inside each other, past the flesh that gives, where thighs and calves are pressed together in fifth position. It also puts the first dancer's thigh past its limit forward (176 degrees)
  when it is lifted high to the side; forward means little for a leg out there, and every other joint of all five stays within its limits.
- The knee of a leg held high is a little too square under tights.
