# Keel hands

**Status:** research prototype, stacked on the shared people (#1367, joined at 10a47061e) and #1248 (furniture), whose clay, camera and piano it uses. Not a supported contract. Not medical.

Hands that grasp a rope, pull a trigger, shake another hand, hold up a dancer, punch, haul on a ship's line hand over hand and make it fast, grip a golf club, slice a cucumber, play the opening of a Chopin étude, a shanty on an Anglo concertina and a hymn on a tin whistle. Each is moved by 41 muscles pulling on tendons. All Capstan: the muscles, the skin, the pictures and the instruments' sound. There is no C host, shader, graphics card, imported mesh, scan or recorded movement.

![A hand on a rope](images/rope.jpg)

## Use it

```java
LivingHand h=living_hand(bones(1000,1000),1000,resting());   // size, thickness and strength, in thousandths
Will k=will_();List<Held_> things=new List<Held_>();           // things: what is there to touch
for(int t=0;t<1000;t+=1){                                    // a thousand milliseconds
    if(t%4==0){k.order(h,fist().thumb(-10,40,5,5),4);}       // what is wished for becomes nerve signals
    h.live(things);}                                         // muscles, bones and touch, one millisecond
```

| Program | What it does |
|---|---|
| `programs/hands DEED WHEN SAMPLES WIDE YAW` | A picture: 0 rope, 1 trigger, 2 handshake, 3 lift, 4 strike; add 10 to see beneath the skin |
| `programs/chopin TEMPO BARS WHEN SAMPLES WIDE VIEW` | A picture of the étude at one moment |
| `programs/chopin_sound OUT.wav TEMPO BARS` | The étude as sound, made of the keys the fingers really pressed |
| `programs/squeeze TEMPO WHEN SAMPLES WIDE VIEW` | A picture of the concertina being played: 0 from the front, 1 right hand, 2 left hand, 3 as the player sees it |
| `programs/squeeze_film`, `film.sh` | The same as numbered pictures, and those joined to the sound as a film |
| `programs/versuch STEP FIRST EVERY ROUNDS` | C. P. E. Bach's scales from the table in keel-movement (#1366), practised, and what went wrong in each |
| `programs/scale_film HANDS FIRST LAST STEP SAMPLES WIDE VIEW ROUNDS`, `programs/scale_sound OUT.wav HANDS ROUNDS` | His C major as pictures, and its sound |
| `programs/passages STEP FIRST EVERY ROUNDS` | The rest of his chapter, figures XL to LXVI: chords, thirds, held notes and leaps, practised |
| `programs/pieces WHICH STEP ROUNDS`, `programs/piece_film WHICH FIRST LAST STEP SAMPLES WIDE VIEW`, `programs/piece_sound OUT.wav WHICH` | The two whole pieces that end his chapter: practised, as pictures, and as sound |
| `programs/pipe TEMPO`, `programs/pipe_film TEMPO FIRST LAST STEP SAMPLES WIDE VIEW`, `programs/pipe_sound OUT.wav TEMPO` | A tune on a tin whistle: which holes are really shut, as pictures, and as sound |
| `programs/whistle_try` | The whistle alone, against what was measured on a real one |
| `programs/line TASK THICK LOAD PHASE SAMPLES WIDE VIEW` | A picture of two hands hauling (0) or easing (1) a line |
| `programs/worn SIDE POSE SAMPLES WIDE YAW` | A hand worn by a plain arm, to see that there is no seam |
| `programs/belayed THICK LOAD HOW SAMPLES WIDE` | A picture of a line being made fast on bitts |
| `programs/club THICK ACROSS SAMPLES WIDE VIEW` | A picture of golf's overlapping grip |
| `programs/slice WHEN SAMPLES WIDE VIEW` | A picture of a cucumber being sliced |
| `programs/line_learn THICK LOAD`, `line_table.sh` | Works a hand on a line by its muscles and writes `lib/line_table` |
| `programs/shanty_sound OUT.wav TEMPO` | The shanty as sound, from the reeds |
| `programs/record PIECE TEMPO EVERY` | What the hands did, as rows of text: 0 the shanty, 1 the étude |
| `programs/rehearse ROUNDS TEMPO` | Practises the shanty and prints what was learnt |
| `programs/practise ROUNDS TEMPO` | Practises the étude and prints what was learnt |
| `programs/portrait PERSON SIDE POSE YAW SAMPLES WIDE` | One hand alone, to look at its skin; each PERSON's creases and veins differ |

## Only muscle moves a finger

A `LivingHand` is a closed type. The one way to bend a finger is `nerve(muscle, how much)`; everything after that is mechanics. `refused/` holds two programs that try to set a joint or a tendon directly, and the compiler refuses both.

1. **Wish.** A pose, in degrees.
2. **Will.** Works out which muscles to tell, and how much, for the least effort. Signals change every 2 to 4 ms.
3. **Muscle.** Wakes over about 15 ms and rests over about 50. Its force depends on its length and speed.
4. **Joint.** Tendon force times distance from the joint turns 22 joints with mass, stiffness and stops.
5. **Touch.** Flesh presses on what it meets, with friction, and pushes back on the bones.

**What muscle does not move.** Nothing above the wrist has muscles here. The forearm is carried on a path: along the keyboard, forward in the punch, together in the handshake. The kick of the pistol is a made-up push.

## How it works

| File | What it has |
|---|---|
| `lib/bones`, `lib/sinews` | Lengths and joints; the muscles, their strength and their arms |
| `lib/living`, `lib/will` | A millisecond of life; from wish to nerve |
| `lib/deeds`, `lib/etude`, `lib/scales` | The five deeds; the Chopin, its notes, fingering and keys; scales from a written fingering |
| `lib/as_written`, `lib/passage`, `lib/piece` | Bach's C major; his chords and held notes; his two whole pieces, with what was learnt of them |
| `lib/whistle`, `lib/piper`, `lib/piped`, `lib/asked_pipe` | How a tin whistle sounds; two hands fingering it; how it looks; its tune as a movement for a robot |
| `lib/pedals` | A pianist's two feet |
| `lib/practice` | Plays a piece again and again and keeps the corrections that help |
| `lib/skin`, `lib/studio` | Skin over those bones: creases, nails, veins, tendons that stand out when they pull, pallor where it is really pressed |
| `lib/complexion` | What shows through skin: a nail's bed of blood, which pales under a press, the blood in skin of any tone, and the net of fine furrows. Asks only for a camera's `Look_` and the tones, so bodies use it too |
| `lib/under` | Bones, tendons and muscles alone, redder as they work |
| `lib/props`, `lib/scenes`, `lib/recital` | Rope, pistol, sleeves; the pictures; the piano |
| `lib/bellows`, `lib/player`, `lib/squeezed` | The concertina: its buttons, air and moving ends; two hands playing it; how it looks |
| `lib/reed`, `lib/wire`, `lib/strings`, `lib/room` | How a free reed sounds; how a piano's string, hammer and board sound; the concertina's wooden ends and the room |
| `lib/knife`, `lib/sliced` | Slicing: the cut, the knife hand and the hand that holds; how it looks |
| `lib/pinch`, `lib/cupped`, `lib/penned`, `lib/guided` | A thin stick between thumb and two fingers; a tumbler; a spoon held as a pen is; a table knife under the index finger. From Keel eating (#1400) |
| `lib/belay`, `lib/clip` | Turns round a post, making fast, coiling; clipping a hook on |
| `lib/line`, `lib/heave`, `lib/roped` | A hand on a line or a handle, by its muscles; throwing a coil; how hauling looks |
| `lib/line_table` | The same worked out beforehand, for a crew, a game or a robot. It needs nothing else here |
| `lib/recording`, `lib/asked` | What the hands did, row by row; what they were to do, in the form a robot reads |

![Beneath the skin](images/rope-beneath.jpg)

## Checked

`research/keel-hands/check.sh`, after `make native`, about nine minutes on four free cores:

| What | Result, native compiler |
|---|---|
| Grip on a 28 mm bar, every bending muscle told to do its most | 465 N. Men measured 355 to 538 N |
| Grip on a 40 mm bar | 346 N, just under that range. Reported, not counted as a check |
| The same with muscles half as strong; with no nerve told anything | 201 N; 0 N |
| Thumb, with the bones `own_bones` gives | About 70 mm from root to tip in a man, as Greiner measured in 1991. The orchestra's hands still have a thumb 8 mm shorter |
| Open hand, and a fist | Every finger joint within 9 degrees of what was asked |
| Rope | Asked for 80 N, could hold 106; slips 18 mm as the hand closes, then stays |
| Lift | 24 kg on one hand, fingers straight; the wrist is pushed back to 77 degrees |
| Punch | Lands with 1290 N; the wrist gives 4 degrees |
| A posed hand on bars 25 to 61 mm thick | Every finger touches, and the thumb too, except on the thinnest, where it meets the fingers first; none sinks in more than 0.7 mm |
| Skin | 800 open edges in 969,186 triangles: nearly closed, not quite |
| Étude, 8 bars at ♩ = 44, after practice | 140 of 140 notes, 9 other keys grazed. Without practice, 12 grazed, which fails the check |
| Left hand's octaves | Down for 92 percent of their written time; the rest is the reach to the next |
| Right thumb, going up | Strikes from under the hand 12 times of 12 |
| C major, two octaves up and down, 300 ms a note, not practised | 29 of 29 notes in each hand; one other key in the left, none in the right |
| Thumb in that scale, after the third or fourth finger | Strikes from beneath the index finger 3 times of 3 in each hand |
| C. P. E. Bach's C major, figure I, right hand | 11 of 11 notes, no other key. Checked only where keel-movement (#1366) is present |
| Étude at ♩ = 88, not practised | 115 of 140, 26 grazed. Not good enough to be a check |
| Eight winds, trombone included, first two phrases of the orchestra's tune | 30 of 30 notes on each with every finger, key, hole and slide right |
| Violin, whole tune, said in phrases and rocked for warmth | 62 of 62 notes stopped in their places |
| Viola, cello and double bass, first two phrases | 30 of 30 on each, within 13 cents of where the finger was meant to be |
| The same tune at the piano, in phrases, not practised | 62 of 62 keys, no more than two others; the arm lifts 45 mm at each rest with the hand hanging |
| The same with chords in the left hand, after practice | 133 of 133 notes sound. The right hand, which learnt note by note, touches no other key; the left thumb brushes the G below middle C five times, at 70 to 148 mm a second. Keys go down within 6 in 100 of the speed asked in the right hand and 11 in the left, on average |
| Both pedals | The right one changes just after every new chord; the left one is down for the quiet passages. The feet's strength and the pedals' springs are assumed |
| Kettledrums | 40 strokes of 40, none more than 3 ms off its beat |
| Tin whistle, its seven notes blown as hard as a real one was | 6 to 20 cents from true. All holes shut and blown twice as hard, it jumps the octave |
| Amazing Grace on it, at ♩ = 100, not practised | 35 of 35 notes with every hole shut or open as it should be |
| The Drunken Sailor, verse and chorus, at ♩ = 100, after practice | 119 of 119 notes, no other button, 1 ms out on average. Before practice, 4 other buttons |
| Its bellows | Going the right way for every note; the ends go from 55 to 222 mm apart, out of 250 |
| Its 14 reeds | Within 1 cent of their notes at 600 Pa; the slowest takes 75 ms to speak. Blown from 300 to 800 Pa, the A goes 9 cents flat |
| How bright it is | The octave round 4,000 Hz is 9 dB below the whole and that round 8,000 is 32 below. Sampled single notes of accordions and a harmonica are 11 to 15 and 19 to 30 below; they were only measured against, and nothing of them is in the sound |
| With no strength in the hands' muscles | No notes |
| A 38 mm bar pulled lengthways through one hand | Held to 360 N if skin rubs on it as on aluminium. People pulled 274 N on average, so this is a strong hand |
| Hauling a 20 mm line at 100 N a hand | Does not slip; at 250 N it runs through the fingers |
| A 6 mm stick, a 70 mm tumbler, a spoon held as a pen is | Held by muscle, still, and pressed no more than 2 mm into the flesh. The stick would slip at 1.1 N, the tumbler at 7.2 N (full, it weighs about 4), the spoon at 0.55 N |
| Heaving a 600 g coil | Leaves at 40 degrees after 6 tries; opened too soon, it drops on the back swing |
| `lib/line_table` against the muscles | Within 1 degree |
| A piano hammer on middle C | Off sooner the harder it strikes: 2.6, 2.1 and 1.9 ms at 0.5, 2.5 and 5 m/s |

`programs/chopin_sound`, `programs/shanty_sound`, `programs/scale_sound`, `programs/piece_sound` and `programs/pipe_sound` are not built by `check.sh`: `lib/halyard/wave_write.cap` is in #1247, whose compiler trusts it and this branch's does not. It was built there.

## The Chopin

Étude in C, op. 10 no. 1, bars 1 to 8, from the first French edition as encoded by the Fryderyk Chopin Institute. That edition asks for ♩ = 176. **These hands play it at a quarter of that speed.** At half speed they miss about a fifth of the notes. Ninety rounds of practice at ♩ = 58 reached 127 of 140 with 17 wrong, so that was not kept. This is a slow practice and not a performance.

The hands follow C.P.E. Bach's *Versuch*:

- **The thumb goes under.** Going up, it passes beneath the hand while the fourth and fifth fingers play, strikes from there, and the hand travels over it. Coming down, the hand is carried over the thumb. Bach wants bent fingers with the thumb close to them (part 1, chapter 1, § 12 and 13).
- **The hand stretches and does not leap** from note to note (§ 14).
- **Slurred notes are held** (chapter 3, § 18); Chopin writes *Legato*. The right hand holds each key until the next has struck, or until its reach runs out, which is 56 percent of the written time on average.
- **The left hand holds its octaves** and does not strike the tied ones again. In bar 1 both hands have the same C: the left thumb lends the key for one semiquaver, then takes it back without a sound.
- **The sound follows the fingers.** A string rings while its key is down or the pedal holds it.

**Practice.** `lib/practice` changes only the wish: where each finger aims, how deep, how soon, how clear of the keys and how long. What it learnt at ♩ = 44 for all eight bars is kept in the library; other speeds and lengths are played unpractised.

Fingering is the edition's own, and all 124 of the right hand's notes were compared with it.

**Scales.** `lib/scales` plays any single line from its notes and a finger for each. The arm sweeps evenly, as far as each finger can reach; the playing finger comes first and idle ones make way without crossing it.

**C. P. E. Bach's own fingering.** His table, from the *Versuch*, is shared with the robot hand (#1366). All 134 fingerings of figures I to XXXIX were played at 300 ms a note, each practised for up to eight rounds and its best round counted: **1,331 of 1,364 notes, 88 other keys pressed, 64 fingerings with no fault.** C major is clean with both hands together, 22 notes of 22. The faults are mostly the third and fourth fingers, and mostly the right hand's. Small changes to how the hand is placed can lose a note or two, so these figures belong to this version of the code.

**The rest of his chapter**, figures XL to LXVI: chords, thirds, held notes, leaps and changing fingers on a held key. All 295 passages at 300 ms a sixteenth, each practised for up to six rounds and its best round counted: **1,712 of 1,810 notes, 185 other keys pressed, 145 passages with no fault**, and notes held for 78% of their written time on average. Many chords are held in full; the long held notes of figure LVII only for about half. Nearly half the misses are the third finger's, a quarter the fourth's; the worst are wide chords with a black key for a middle finger, which practice does not cure. For each passage the hand first tries going in towards the black keys by 10 mm and by 45 mm, an idea of the robot hand's, and keeps the better; that saves wrong keys more than it finds notes. Idle fingers are held up out of the way. **It cannot yet change fingers on a held key** (figure LXI, four passages): it lets go too soon, the key comes up, and each is counted as a fault. Letting the fingers reach straighter for wide chords was tried and played fewer notes.

**His two whole pieces**, which end the chapter, each fingered for either hand alone all the way through. At 300 ms a sixteenth, the best of 25 rounds of practice:

| Piece | Hand | Notes | Other keys |
|---|---|---|---|
| G major | Right | 77 of 78 | 6 |
| G major | Left | 74 of 78 | 3 |
| D minor | Right | 132 of 135 | 14 |
| D minor | Left | 123 of 135 | 10 |

That is slow, and not clean. The left hand's misses are mostly the third and fourth fingers reaching a white key past the thumb or a black one. Practice did not get further after about fifteen rounds.

![The étude](images/etude.jpg)

## The tin whistle

![The tin whistle](images/whistle.jpg)

A whistle in D, held as players hold it: three fingers of each hand on the holes, thumbs behind, the left hand uppermost. It plays *Amazing Grace* to the tune "New Britain", printed in 1829.

- **The sizes are a real one's**, a Clare whistle measured at the Institute of Sound and Vibration Research in Southampton (Proceedings of the Institute of Acoustics 28, 2006): tube, holes, window and windway.
- **The sound is the air's.** The jet from the windway is bent by the air swinging in the window, crosses to the lip a little late, and pushes the tube (the model of arXiv:1601.05545). Nobody tells it a pitch. The seven notes come out 6 to 20 cents from true with nothing adjusted to tune them.
- **A hole is shut only if a fingertip shuts it.** How far each pad is off its hole's rim is measured every millisecond, and the leak is part of the sound.
- **Assumed:** how far the lip stands from the jet's middle, how unsteady the breath is, how far a fingertip's pulp fills in round a rim, that breath keeps the air at 28 degrees, and how sharply waves too short to grow in the jet are left out. That last was chosen so that the low notes speak as the real one's do.
- **Not here yet:** a mouth, breath as muscle, ornaments (cuts, taps and rolls), vibrato, and practice. The even harmonics of the low notes are weaker than the paper's description of a real one.
- The arms keep the whistle still in each palm; only the fingers and thumbs are muscle.

## The orchestra

Thirteen instruments so far, all playing the theme from Beethoven's ninth symphony (1824): violin, viola, cello, double bass, flute, oboe, clarinet, bassoon,
horn, trumpet, trombone, tuba and kettledrums. `violin_rows`, `wind_rows` and `drum_rows` write what the hands, bow, breath and lips do, a row a millisecond, and
keel-physics turns that into sound. `piano_rows` does the same for a pianist's hands and feet, a line for each key and for each movement of a pedal.

- **Nobody tells a string it is stopped or a hole that it is shut.** Both are read off where the fingers have got to, and `orchestra_checks` asks, half way through each note, whether they are all right.
- **The tune is said, not counted** (`lib/phrasing`). Its four phrases have a character each: quiet and joined; warmer; light, with the notes standing clear; full and broad, then dying away. `lib/bowed` makes that into a bow's speed, weight and distance from the bridge, and `lib/breath` into breath, lips and tongue. The numbers are our choice, as a player's are, but set beside real ones. Twenty-two pianists at the theme of Mozart's K. 331, built of four bars and four like this tune
  ([Vienna 4x22](https://github.com/CPJKU/vienna4x22), Goebl 1999), let the beat go up and down by 18 in 100, take a quarter to a half longer over a phrase's last beats, grow for three quarters of it and are gone within a bar; the Bach10 players, at hymns,
  move the beat by 5 in 100. Ours first moved by 2 or 3; now by 5 to 8, each phrase growing to one note and falling away.
- **The violin's bow lies as heavily as a finger makes it.** The first finger leans on the stick 39 mm in front of the thumb, so the same weight on the string takes little at the frog and a lot at the tip. Over the tune the string gets within about a sixth of what was meant, worst at accents. How fast the bow goes and where on the string are planned, for the arm has no muscles here.
- **The clarinet player has a mouth.** Quiet is firm lips and a breath about a quarter over the least that speaks, since with less the sound is hollow; loud is looser lips and a strong breath. A tongued note starts with the lips a little loose and only 20 ms of tongue, where players take about 35 (Pàmies-Vilà and others 2018): with more, or with tighter lips, this reed starts the register below too, and the note grunts. The breath stops and the lips open for 480 ms, only between phrases; within one, the notes are joined in twos, threes and fours. The lips are fitted to keel-physics's reed.
- **Beside real players.** The playing was measured against one violinist and one clarinettist in the [Bach10](https://github.com/flippy-fyp/bach10_v1.1) recordings, 460 long notes each; nothing of theirs is in the sound. In keel-physics, without a room (theirs in brackets):

  | | Violin | Clarinet |
  |---|---|---|
  | Dip where two notes join | 8 dB for 35 ms (12, 60) | 7 dB for 45 ms, half of them slurred on purpose (13, 65) |
  | The same note again | 8 dB (5) | 8 dB (12) |
  | A long note is loudest | 83% of the way (82) | 12% of the way (9) |
  | Vibrato | 5.6 a second, 10 cents (5.5, 12) | none (none) |
  | From soft notes to loud | 8 dB (8) | 7 dB (8) |
- **A finger feels its string.** When it begins to slip off sideways, it aims back. The violinist also hears a held note that is out and moves the finger until it is right, and has practised every note of the tune: where to put the finger down, when, and how far to rock. The bow has practised too: each note was played, heard and bowed again until the line rose and fell as meant, to within 2 dB. The fingers press with 2.6 N in the middle, where players' are measured at about 2 to 4 ([Kinoshita and Obata 2009](https://doi.org/10.1121/1.3139908)).
- **A pianist's loudness is how fast the key goes down** (`lib/etude`, `lib/keyed`). Fingers alone reach about 260 mm a second at the front of the key; slower, a finger takes longer about it, and louder, the arm comes down behind it, up to about 950. Real keys go at 300 to 500 for a middling loudness and seldom over 1,000 ([Askenfelt and Jansson](https://www.speech.kth.se/music/5_lectures/askenflt/motions.html)). Each note is asked for the loudness its phrase has just there, and the player, hearing itself, corrects it. The tune is louder than what lies under it, and about 17 ms ahead of it, as pianists play it ([Hu and others 2026](https://webspace.eecs.qmul.ac.uk/s.e.dixon/pub/2026/HuEtAl-TISMIR2026.pdf)).
- **The pianist has feet** (`lib/pedals`). The right one lets the sustain pedal up as each new key goes down and presses it again once the last string is quiet, only half way for quick notes and not at all for notes meant to stand clear. The left one goes down for the quietest phrases. A foot can push a pedal but not pull it. The left pedal slides a grand's hammers sideways and brings an upright's nearer the strings; the foot does the same for both, and `piano_rows` says which it is.
- **The opening of the Nutcracker** (`lib/nutcracker`): the first violins' eight bars of Tchaikovsky's Miniature Overture (1892), read from an arrangement of 1922, with short thrown bows. Its second violins and violas are not here yet.
- **On the big strings the arm helps.** On a viola, cello or double bass the arm carries the hand by up to 26 mm, so that each finger stands easily over its note.
- **From published sources:** the clarinet's holes (Dalmont and others, arXiv:physics/0309051), the flute's (Boehm's schema), the violin's neck and bow, and the weight that holds a trumpet's valve half way.
- **Assumed:** where nearly all other keys lie, how far they go and what they take to press; the necks of the three larger strings; the trombone's weight and places; everything about breath and lips; the arms' paths.
- **Not here yet:** the bow hand on a viola, cello and double bass is the violin's, and how much heavier and slower those bows go is a guess; the horn player's right hand in the bell and the trombonist's left; percussion with sticks other than kettledrums; harp and celesta. Whether the pinch on the trombone's slide would hold is not worked out. The bassoon's half hole is late on two quavers in the third phrase, which the check does not reach.

## From sheet music

- **A sheet is a MusicXML file** (`lib/score`), as nearly every music program writes. Nothing is set by hand for a piece. Read: notes, ties, slurs, dots and lines over notes, loudness and hairpins, tempo, pedal, plucking, trills, turns, grace notes, repeats and first and second endings. Not read: da capo and dal segno.
- **A piano, or a clarinet with a piano** (`lib/sight`, `sight.sh`).
- **A string quartet** (`lib/strung`, `lib/adorned`, `strung.sh`). Each player works out fingers and bows, then practises each note until the finger lands on time and in place; one who has met the same three notes before starts from what was learnt there. Bows change where the sheet has no slur. Whoever has the tune is a little louder.
- **The bigger the string, the more the bow's weight flattens it**, by about 10 to 30 hundredths of a semitone on a viola and a cello in keel-physics. Their players put the finger that much nearer the bridge.
- **Tried on** two of Haydn's quartets, the theme of Op. 76 no. 3 and the opening of Op. 76 no. 1, from [OpenScore String Quartets](https://github.com/OpenScore/StringQuartets) (CC0), typed from Wilhelm Altmann's edition for Eulenburg, out of copyright; and on four pieces from Bach's suites for a cello alone, from the [Mutopia Project](https://www.mutopiaproject.org), public domain: the prelude, the sarabande and the gigue of the first ([517](https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=517), typed from Schirmer's edition of 1916) and the first bourrée of the third ([890](https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=890), from the Bach-Gesellschaft's).
- **What Bach taught the cellist.** A finger that will be wanted again in the same place lies still while the bow goes over the other strings, and the arm comes further round the neck the higher the string. The arm goes down the neck as far as the highest notes need, and the fingering says which string each note lies on, so that a high note and a lower one that take turns are played on two strings with the hand up between them. A note that can't be got with one finger is tried with another. In one playing of the prelude the middling note was 4 cents out, and 19 of 668 were more than 30 cents out in their middle or 80 at their start; in the gigue 3 of 207.
- **What the suites taught the cellist.** A bow a quarter lighter: with more, notes sound up to 80 cents flat over a finger in its right place. A finger lets go only when it feels the lower one down, or, before an open string, as the bow turns; else the open string is heard between them. On the two thick strings the bow lies further from the bridge, lighter on the G string, and has its weight on before it gathers speed; quick notes on the G string then speak in about 40 ms, not 100. The lowest string is still slow.
- **Alone.** A line with nobody under it often runs on without a rest, and was once taken as a single phrase from end to end. Now it is cut at the bar lines where it best can be, two to six bars apart: where a bar comes to rest on the home note or the fifth above it, or follows a long note. Each phrase grows and fades, the line grows as it climbs from bar to bar, and the low note that a broken chord stands on gets a quarter more than its time, which the notes after it make up. Seven recordings of this very prelude have been measured by [others](https://doi.org/10.1093/em/cav091), and a cellist's many performances of the sixth suite's [here](https://pmc.ncbi.nlm.nih.gov/articles/PMC5047881/): slower where a phrase begins and ends, quickest just past its middle. How much is ours, by judgement.
- **Two strings under one bow.** A chord is broken from the bottom, as players do, and its top two notes sound on together, the bow lying between their strings with more weight. In practice both are listened to. Open strings are taken where they can be: a fifth would want two fingers on one spot. In the sarabande's chords each note was within about 20 cents. The cello's strings must be tuned a little sharp for our rows, with the bow on them as players do (6, 5, 2 and 4 thousandths, the lowest first), since the bow flattens an open string as well as a stopped one.
- **Low and long.** Past about two newtons a long low note on a cello starts true and then sags by up to 60 cents, so the bow is only a little heavier beyond that. Found by weighing the same playing four ways.
- **Strummed.** Plucked notes written together are swept over in one go, about 15 ms from string to string, as on a guitar. The left hand has the whole chord in its shape 100 ms before, for by 75 one finger in five was late, and all the strings ring on until the next. How fast the sweep goes is our own judgement.
- **Not here yet:** a finger that plucks by its own muscles: when and how hard is planned.

## The concertina

![The concertina](images/concertina.jpg)

A 20-button Anglo in C and G, held as players hold it: palms under the straps, thumbs outside, the left end on the knee, the right thumb on the air button. It plays *The Drunken Sailor*, a capstan shanty older than any copyright, with chords on the off beats in the right hand. The setting was made for this library.

- **Each button is two notes**, one pressed and one drawn. The tune lies along the C row so that its D minor bars are all drawn and its C major bars all pressed, and the bellows turn with the harmony.
- **Each finger keeps its own buttons**: index the fifth from the little finger's end, middle the fourth, ring the third, little finger the first two.
- **The air is followed.** The arms push with a force; how far the ends then go depends on the air that leaves by the open buttons.
- **The reeds are not told to sound.** Each is a steel tongue in a slot with air forced past it, worked out 192,000 times a second. Below a certain pressure it stays still.

The arms have no muscles here. They are given a force to push and draw with.

| Left hand | Right hand |
|---|---|
| ![Left hand](images/concertina-left.jpg) | ![Right hand](images/concertina-right.jpg) |

- **The bellows** have five folds of black leather, with papers of gold stars, as catalogue entries for Lachenal Anglos at the Horniman Museum describe them. The pattern was drawn for this library and is no maker's. They open as far as an old Lachenal or Crabb does, 250 mm, and are played in the middle of that. The card does not stretch, so the folds grow shallower as they open.
- **For film, the skin is made once** and carried by the bones (`carried_on`). Creases then do not deepen, nor skin pale, as fingers bend and press; stills are made afresh and do both.

## A line in the hands

![Hauling](images/hauling.jpg)

A hand holds a line by squeezing it and by rubbing, and nothing else. Pulled harder than that, the line runs through the fingers, and the hand feels it a tenth of a second later and grips harder. Hauling goes hand over hand: hold for three fifths of the round, open, come off, reach past the other hand, and shut again while going with the line.

By squeezing alone one hand holds about 70 N on a 9 mm line, 141 N on 20 mm and 228 N on 32 mm. That takes rubbing as 0.5, between a bare hand and a cotton glove on aluminium; no measurement on rope was found. A crew that must hold more takes a turn round something.

**Throwing a heaving line.** A coil of 600 g hangs in the curled fingers and is swung underarm. It pulls outwards with up to 127 N, and only the fingers stop it. When the hand is told to open, the muscles take their time, and the coil goes when nothing holds it any longer. The thrower learns how early to open: after six throws the coil leaves at 11.8 m/s, 40 degrees up. The arm's swing and the line's flight are not muscle or rope physics here.

**Making fast.** ![Making fast](images/making-fast.jpg)

Each turn round a post takes up part of the load by rubbing (Euler and Eytelwein's rule, with 0.25 for rope on a post, assumed). `belay` takes turns on the first post until one hand can hold what is left, then lays figures of eight until less than 5 N is. On bitts, 5200 N comes down to 42 N after three turns, and to 1 N after four crossings. It says where the line lies, where the hand leads it, and what the hand must still hold. The arm's way round the posts is not muscle here.

**Coiling.** One hand keeps the coil and the other brings in 1.3 m at a time. This is a written path, not muscle; the fingers are the line table's.

**Clipping on.** The thumb pushes a sprung gate in by its muscles. The hook goes over a 14 mm lanyard only if the gate is open wide enough, so a weak thumb never gets it on, and neither does a thick line.

## A golf club

![The overlapping grip](images/overlapping-grip.jpg)

`overlapped` closes the upper hand on the club, puts that hand's thumb and first two fingers in the lower hand's way, and lets the lower hand's muscles shut on club and fingers together. The little finger comes to rest on them. How far the club crosses the palm, 35 degrees here, is for the caller to choose; it is not from a source.

**Any handle.** `round_a_handle(thick, across, firm)` closes the same hand round a racquet, a bat or a spade, slanting across the palm as asked.

## A hand for a body to wear

`worn_on` puts the wrist and hand, with the pose it has, into somebody else's clay, melted into the arm with no seam; `worn_skin` then lays its creases, veins, nail folds and colour on that skin. Each of `s.nails` has two parts: the plate, and the skin that folds round it, which should be given the same stock as the body's skin. `hand_at_rest`, `hand_curled` and `hand_shut` give a pose at once, with no time run.

`lib/worn` gives poses for figures in a picture. `wished(curl, fan, thumb)` takes three numbers from 0 to 1000. `closed_on_bar(size, stout, middle, along, thick)` closes each joint until the bone beyond it touches, and brings the thumb round from the other side. `worn_creases` presses in the lines of the skin and leaves its colour numbers alone. A body needs only the files listed as `WORN` in `sources.sh`.

## Sound

Nothing is recorded, and no sound is looked up. The piano's strings are pushed by a felt hammer and push a spruce board, and what is heard is the air the board moves. Partials added up by formula, as the first version had, are gone.

- **Not measured against a real instrument.** The reed's sizes are assumed. The piano's strings and hammers are from published measurements of three notes; the notes between are estimated.
- **The hammer leaves the string too soon**: about 2.1 ms for middle C at 2.5 m/s, where about 3 was published.
- **The board does not push back on the strings**, and there is no knock of keys or buttons, and a simple room: six flat walls, eleven bounces. The concertina's ends are a small chamber, a hole and a pierced lid, with sizes that are assumed.

## Slicing a vegetable

![Slicing](images/slicing.jpg)

- **The cut** costs what fracture tests on cucumber found, 125 joules a square metre inside and 450 in the skin (Jamdagni and Jia). Drawn along as it goes down, the knife needs about 3.5 N; pressed straight down it needs more. That is why cooks slide the knife.
- **The knife hand** holds the handle by its muscles. What pushes back on the blade turns the hand at the wrist, and the wrist's muscles hold it. The arm's path is written down.
- **The other hand** is curled into a claw. Its fingertips press on the food, and the flat of the blade rides on the knuckles, so a slice is as thick as the hand has stepped back. Flesh as low as the edge ever goes stays 3 mm or more behind the blade.
- **Not here yet:** the food rolling or slipping, the pinch grip on the blade, chopping with a rocking knife, peeling. The slices are laid down by rule, not dropped by physics.

## For robots

- **What is to be done:** `lib/asked` writes the shanty as a `Movement` ([keel-movement](https://github.com/DavidFernee/Capstan/pull/1366)): which fingertip touches which button, when, how fast and how hard, and how the moving end goes. It needs that pull request, and `check.sh` says so where it is missing.
- **Hauling, as a movement:** `lib/asked_line` says the same for a line: where the palm and each fingertip lie on the moving rope, when they take hold and leave, and how hard they press to hold it by rubbing.
- **The whistle, as a movement:** `lib/asked_pipe` says which fingertip shuts which hole, when, how fast it comes down and how hard it lies, measured from the hands as they play. The breath is not part of a movement; `breath_for` in `lib/piper` gives it for each note. The thumbs carry only what they do here, 0.35 N each, because the tube is held still: whoever holds a real one must also bear the fingers' push, up to about 3 N a hand.
- **What was done:** `lib/recording` writes joint angles and speeds, muscle pulls, contact forces and fingertip places, with the notes struck, missed and grazed.

These come from a simulated hand. No robot has played the concertina yet.

## The other deeds

| | |
|---|---|
| ![Trigger](images/trigger.jpg) | ![Handshake](images/handshake.jpg) |
| ![Lift](images/lift.jpg) | ![Punch](images/punch.jpg) |

## Not right yet

- The pictures of the punch and the étude were drawn before the fuller flesh, the new creases and veins, and the new posture at the piano. They need drawing again.
- Ten of the 41 muscle sizes are not confirmed one by one: five agree only as a group's total, and five are unchecked. The finger tendons' arms at the wrist, the softness of flesh and the speed at which a key sounds are assumed. [SOURCES.md](SOURCES.md) says which.
- The concertina's button spacing, travel and springs are assumed: no maker's figures were found. The layout is from general knowledge and was not checked against a printed chart.
- The dancer's sinews are given 10 percent more stretch than other people's. Without it her fingers curled as the wrist bent back. That figure is assumed.
- The body held in the lift is a padded cylinder, and the punch lands on a bag. There is no partner and no opponent.
- **The table knife.** In a grown hand with measured finger lengths (`lib/guided`, size 1000) the middle finger does not reach the handle from below, and the grip would slip at 0.36 N. Smaller hands hold it.
- **Two hands.** The orchestra and the piano tune are played by a hand with fingers as long as people are measured to have (`bones`). The grips, the line, the scales, the Chopin, the shanty and the tin whistle still use the first hand (`hand_that_learnt`), with shorter fingers and a longer palm, because what was learnt with one is not right for the other: moved over without practice, the Chopin fell to 134 of 140 notes with 23 other keys, and the trigger was not pulled.
- A fist closes fingers first and then the thumb. Asked for all at once, the index finger is caught under the thumb.
- Shapes, colour and poses are judged by eye. No anatomist, pianist, concertina player, dancer or martial artist has looked at them.
- Skin has no mesh of its own to carry fine detail, so pores are laid on in the scene and would slide over a hand that moves. The finest lines of the fingertips are not there.
- `lib/studio` repeats parts of `keel-athletes/lib/paints`; they should become one.
- Pictures take minutes, and none of this is in CI. Those shown were taken before #1280 began leaving some grain in; new ones are a little grainier at the same samples.

[Keel's Acceptable Use Policy](../keel-k7/ACCEPTABLE-USE.md) applies. Everybody here is an invented adult.
