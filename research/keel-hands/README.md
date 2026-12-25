# Keel hands

**Status:** research prototype, stacked on #1280 (athletes) and #1248 (furniture), whose clay, camera and piano it uses. Not a supported contract. Not medical.

Hands that grasp a rope, pull a trigger, shake another hand, hold up a dancer, punch, play the opening of a Chopin étude, and play a shanty on an Anglo concertina. Each is moved by 41 muscles pulling on tendons. All Capstan: the muscles, the skin, the pictures and the instruments' sound. There is no C host, shader, graphics card, imported mesh, scan or recorded movement.

![A hand on a rope](images/rope.jpg)

## Use it

```java
LivingHand h=living_hand(bones(1000,1000),1000,resting());   // size, thickness and strength, in thousandths
Will k=will_();List<Solid_> things=new List<Solid_>();           // things: what is there to touch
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
| `lib/deeds`, `lib/etude` | The five deeds; the Chopin, its notes, fingering and keys |
| `lib/practice` | Plays a piece again and again and keeps the corrections that help |
| `lib/skin`, `lib/studio` | Skin over those bones: creases, nails, veins, tendons that stand out when they pull, pallor where it is really pressed |
| `lib/under` | Bones, tendons and muscles alone, redder as they work |
| `lib/props`, `lib/scenes`, `lib/recital` | Rope, pistol, sleeves; the pictures; the piano |
| `lib/bellows`, `lib/player`, `lib/squeezed` | The concertina: its buttons, air and moving ends; two hands playing it; how it looks |
| `lib/reed`, `lib/wire`, `lib/strings` | How a free reed sounds; how a piano's string, hammer and board sound; the room |
| `lib/recording`, `lib/asked` | What the hands did, row by row; what they were to do, in the form a robot reads |

![Beneath the skin](images/rope-beneath.jpg)

## Checked

`research/keel-hands/check.sh`, after `make native`, about five minutes on four free cores:

| What | Result, native compiler |
|---|---|
| Grip on a 28 mm bar, every bending muscle told to do its most | 465 N. Men measured 355 to 538 N |
| Grip on a 40 mm bar | 346 N, just under that range. Reported, not counted as a check |
| The same with muscles half as strong; with no nerve told anything | 201 N; 0 N |
| Open hand, and a fist | Every finger joint within 9 degrees of what was asked |
| Rope | Asked for 80 N, could hold 106; slips 18 mm as the hand closes, then stays |
| Lift | 24 kg on one hand, fingers straight; the wrist is pushed back to 77 degrees |
| Punch | Lands with 1263 N; the wrist gives 4 degrees |
| Skin | 806 open edges in 960,642 triangles: nearly closed, not quite |
| Étude, 8 bars at ♩ = 44, after practice | 140 of 140 notes, 9 other keys grazed. Without practice, 12 grazed, which fails the check |
| Left hand's octaves | Down for 92 percent of their written time; the rest is the reach to the next |
| Right thumb, going up | Strikes from under the hand 12 times of 12 |
| Étude at ♩ = 88, not practised | 115 of 140, 26 grazed. Not good enough to be a check |

| The Drunken Sailor at ♩ = 100, after practice | 58 of 58 notes, no other button, 4 ms out on average. Before practice, 2 other buttons |
| Its bellows | Going the right way for every note; the ends stay between 60 and 78 mm apart |
| Its 12 reeds | In tune at 500 Pa; the slowest takes 100 ms to speak. Blown from 300 to 800 Pa, the A goes 17 cents flat |
| With no strength in the hands' muscles | No notes |
| A piano hammer on middle C | Off sooner the harder it strikes: 2.6, 2.1 and 1.9 ms at 0.5, 2.5 and 5 m/s |

`programs/chopin_sound` and `programs/shanty_sound` are not built by `check.sh`: `lib/halyard/wave_write.cap` is in #1247, whose compiler trusts it and this branch's does not. It was built there.

## The Chopin

Étude in C, op. 10 no. 1, bars 1 to 8, from the first French edition as encoded by the Fryderyk Chopin Institute. That edition asks for ♩ = 176. **These hands play it at a quarter of that speed.** At half speed they miss a quarter of the notes, so this is a slow practice and not a performance.

The hands follow C.P.E. Bach's *Versuch*:

- **The thumb goes under.** Going up, it passes beneath the hand while the fourth and fifth fingers play, strikes from there, and the hand travels over it. Coming down, the hand is carried over the thumb. Bach wants bent fingers with the thumb close to them (part 1, chapter 1, § 12 and 13).
- **The hand stretches and does not leap** from note to note (§ 14).
- **Slurred notes are held** (chapter 3, § 18); Chopin writes *Legato*. The right hand holds each key until the next has struck, or until its reach runs out, which is 56 percent of the written time on average.
- **The left hand holds its octaves** and does not strike the tied ones again. In bar 1 both hands have the same C: the left thumb lends the key for one semiquaver, then takes it back without a sound.
- **The sound follows the fingers.** A string rings while its key is down or the pedal holds it.

**Practice.** `lib/practice` changes only the wish: where each finger aims, how deep, how soon, how clear of the keys and how long. What it learnt at ♩ = 44 for all eight bars is kept in the library; other speeds and lengths are played unpractised.

Fingering is the edition's own, and all 124 of the right hand's notes were compared with it.

![The étude](images/etude.jpg)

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

## Sound

Nothing is recorded, and no sound is looked up. The piano's strings are pushed by a felt hammer and push a spruce board, and what is heard is the air the board moves. Partials added up by formula, as the first version had, are gone.

- **Not measured against a real instrument.** The reed's sizes are assumed. The piano's strings and hammers are from published measurements of three notes; the notes between are estimated.
- **The hammer leaves the string too soon**: about 2.1 ms for middle C at 2.5 m/s, where about 3 was published.
- **The board does not push back on the strings**, and there is no knock of keys or buttons, no box round the reeds, and a very simple room.

## For robots

- **What is to be done:** `lib/asked` writes the shanty as a `Movement` ([keel-movement](https://github.com/DavidFernee/Capstan/pull/1366)): which fingertip touches which button, when, how fast and how hard, and how the moving end goes. It needs that pull request, and `check.sh` says so where it is missing.
- **What was done:** `lib/recording` writes joint angles and speeds, muscle pulls, contact forces and fingertip places, with the notes struck, missed and grazed.

These come from a simulated hand. No robot has played the concertina yet.

## The other deeds

| | |
|---|---|
| ![Trigger](images/trigger.jpg) | ![Handshake](images/handshake.jpg) |
| ![Lift](images/lift.jpg) | ![Punch](images/punch.jpg) |

## Not right yet

- Apart from the concertina's, the pictures here were drawn before the fuller flesh, the new creases and veins, and the new posture at the piano. They need drawing again.
- Ten of the 41 muscle sizes are not confirmed one by one: five agree only as a group's total, and five are unchecked. The finger tendons' arms at the wrist, the softness of flesh and the speed at which a key sounds are assumed. [SOURCES.md](SOURCES.md) says which.
- The concertina's button spacing, travel and springs are assumed: no maker's figures were found. The layout is from general knowledge and was not checked against a printed chart.
- The dancer's sinews are given 10 percent more stretch than other people's. Without it her fingers curled as the wrist bent back. That figure is assumed.
- The body held in the lift is a padded cylinder, and the punch lands on a bag. There is no partner and no opponent.
- A fist closes fingers first and then the thumb. Asked for all at once, the index finger is caught under the thumb.
- Shapes, colour and poses are judged by eye. No anatomist, pianist, concertina player, dancer or martial artist has looked at them.
- `lib/studio` repeats parts of `keel-athletes/lib/paints`; they should become one.
- Pictures take minutes, and none of this is in CI. Those shown were taken before #1280 began leaving some grain in; new ones are a little grainier at the same samples.

[Keel's Acceptable Use Policy](../keel-k7/ACCEPTABLE-USE.md) applies. Everybody here is an invented adult.
