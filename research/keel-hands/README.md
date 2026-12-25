# Keel hands

**Status:** research prototype, stacked on #1280 (athletes) and #1248 (furniture), whose clay, camera and piano it uses. Not a supported contract. Not medical.

Hands that grasp a rope, pull a trigger, shake another hand, hold up a dancer, punch, and play the opening of a Chopin étude. Each is moved by 41 muscles pulling on tendons. All Capstan: the muscles, the skin, the pictures and the piano's sound. There is no C host, shader, graphics card, imported mesh, scan or recorded movement.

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
| `lib/props`, `lib/scenes`, `lib/recital`, `lib/strings` | Rope, pistol, sleeves; the pictures; the piano; its voice |

![Beneath the skin](images/rope-beneath.jpg)

## Checked

`research/keel-hands/check.sh`, after `make native`, about five minutes:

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

`programs/chopin_sound` is not built by `check.sh`: `lib/halyard/wave_write.cap` is in #1247, whose compiler trusts it and this branch's does not. It was built there.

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

## The other deeds

| | |
|---|---|
| ![Trigger](images/trigger.jpg) | ![Handshake](images/handshake.jpg) |
| ![Lift](images/lift.jpg) | ![Punch](images/punch.jpg) |

## Not right yet

- The pictures here were drawn before the fuller flesh, the new creases and veins, and the new posture at the piano. They need drawing again.
- Ten of the 41 muscle sizes are not confirmed one by one: five agree only as a group's total, and five are unchecked. The finger tendons' arms at the wrist, the softness of flesh and the speed at which a key sounds are assumed. [SOURCES.md](SOURCES.md) says which.
- The dancer's sinews are given 10 percent more stretch than other people's. Without it her fingers curled as the wrist bent back. That figure is assumed.
- The body held in the lift is a padded cylinder, and the punch lands on a bag. There is no partner and no opponent.
- A fist closes fingers first and then the thumb. Asked for all at once, the index finger is caught under the thumb.
- Shapes, colour and poses are judged by eye. No anatomist, pianist, dancer or martial artist has looked at them.
- `lib/studio` repeats parts of `keel-athletes/lib/paints`; they should become one.
- Pictures take minutes, and none of this is in CI. Those shown were taken before #1280 began leaving some grain in; new ones are a little grainier at the same samples.

[Keel's Acceptable Use Policy](../keel-k7/ACCEPTABLE-USE.md) applies. Everybody here is an invented adult.
