# The sound of struck things

`lib/struck.cap` works out the sound of a bar or plank from what it is made of, its size and what hit it. No recording is used. The stiffness, weight and damping come from the [materials library](../keel-materials/README.md).

1. **The blow.** A round-headed hammer presses in as [Hertz](https://en.wikipedia.org/wiki/Contact_mechanics) has it: newtons, sample by sample. A hard thing is hit for a shorter time, which wakes higher pitches.
2. **The pitches.** Eight of them, from Euler and Bernoulli's rule for a free bar.
3. **The ringing.** Each pitch is a weight on a spring, pushed by the blow and dying at the material's own rate.

`Ringing.sounds(push,rate,samples)` takes any force against time, so a hoof, a hull or a falling pan can be the blow.

## Against a real bar

A steel bar 1 m by 70 mm by 10 mm, hung on threads and struck ([measured, table 2](https://www.mdpi.com/2673-3161/1/2/10/html)). The aim, 5%, was set before the first run.

| Pitch | Measured, Hz | By its own stiffness and weight | By the library's mild steel |
|---|---|---|---|
| 1 | 50.83 | 51.98 (+2.3%) | 53.17 (+4.6%) |
| 2 | 140.40 | 143.27 (+2.0%) | 146.52 (+4.4%) |
| 3 | 274.74 | 280.92 (+2.2%) | 287.30 (+4.6%) |
| 4 | 456.94 | 464.37 (+1.6%) | 474.93 (+3.9%) |
| 5 | 678.90 | 693.69 (+2.2%) | 709.46 (+4.5%) |

The other checks are against formulas, not measurements: cycles counted in the sound, how fast it dies, and Hertz's greatest push and time. How loud each pitch is has not been compared with anything real.

Two checks failed on the first run. The hammer's push was 0.7% low because tiny steps were lost in rounding; it is now kept finer. The other was a wrong check: it expected oak to keep under a third of what steel keeps after 0.4 s, a guess. It keeps 31 thousandths to steel's 75. The check now is that oak's last pitch dies at the rate its damping gives.

## Damping

From [Principles of Vibration, table C.1](https://www.globalspec.com/reference/74164/203279/appendix-c-assorted-material-constants), read in a summary, not in the book. Its "damping factors" are taken to be shares of critical damping. All timbers share one range. Real things lose more where they are held, so a bar bolted down rings for less time than this.

## Not right yet

- Only free bars. No plates, shells, pots, hulls or curved shoes.
- What is struck does not move while it is struck, and nothing dents.
- How well a bar is heard is a simple rule for a thin bar in air, not worked out from the air itself. There is no room round it.
- Thick or short bars come out too high, since the rule takes them as thin.
- The crash model is too smooth to make its own noise: it has no folding or tearing.

# Trodden ground

`lib/trodden.cap` works out the thud of ground under a foot, hoof or pad from the push and what the ground is made of (`research/keel-materials/lib/ground.cap`).

```
Thud t=thud(loess_(),area);                    // the ground; the area, m2
List<int> s=t.sounds(push,rate,samples,away,along);  // newtons sample by sample; metres; along the ground Q_ONE, straight above 0. Pascals
```

The ground is a deep, even, springy block. How far it gives under a round foot is Lysmer and Richart's spring (1966). What is heard is all the ground that moves, not only the patch under the foot: Lamb's answer for a push on such ground (1904), taken at the slowness of sound in air. The method came from the work on horses' hooves in `keel-twin`, and is worked out again here. Until late on 25 December 2026 only the patch was counted, which made firm loess 11 times too quiet and gave the ground the wrong order of loudness.

It does not hold for ground whose waves are as quick as sound in air (343 m/s) or quicker, such as rock. There `known` is false and nothing is heard, rather than something wrong.

| 5,000 N coming and going in 12 ms on 100 cm2, heard along the ground at 1 m | Sinks | Loudest | Figures |
|---|---|---|---|
| Firm loess | 0.13 mm | 0.38 Pa | measured at Beersheba, over the top 12 m |
| Loess trodden to dust | 1.06 mm | 0.86 Pa | **supposed** |
| Dry sand | 0.40 mm | 0.40 Pa | **supposed** |
| Rolled gravel | 0.19 mm | 0.57 Pa | **supposed** |
| Stony ground | 0.08 mm | 0.26 Pa | **supposed** |

What matters most is how fast a shake goes through the ground, and it was found for firm loess only. The rest are round guesses and `supposed` says so in the code. Ten checks in `programs/trodden_checks.cap` compare the arithmetic with the formulas worked out apart from it. **No real footfall on soft ground has been compared.**

Only the thud is here: no crunch of stones, hiss of sand, clink of a shoe or echo (for stones and echoes see below). A foot that digs in loses energy that this does not count, so the loud soft grounds are probably too loud. What it does make is a hole that air must fill, and `hole_left` gives that sound: for a galloping hoof it is several times the thud.

# Forces at touches

`lib/felt.cap` reads the newtons at every touch of a body after a step, for fingertips, feet and wheels. Eight checks in `programs/felt_checks.cap`: weight at rest, a stack, a slope, sliding, and 72 tonnes, each within 5 parts in a million of what it must be. A bounce is not counted; the engine settles it by itself.

# Held against real recordings

From 25 December 2026 the sounds below were measured beside real ones: how much of each lies in every octave, how sharply it rises and falls, how peaky it is. The recordings are CC0 and CC BY clips of [ESC-50](https://github.com/karolpiczak/ESC-50), whose `LICENSE` names the maker of each. **They were only measured. None is in this repository and none is part of any sound.** What follows are dB below the whole, by octave. The method was run once, by hand, and is not part of the checks.

| Middle of the octave, Hz | 125 | 250 | 500 | 1,000 | 2,000 | 4,000 | 8,000 |
|---|---|---|---|---|---|---|---|
| Aircraft from the seat | -5 | -10 | -13 | -16 | -22 | -36 | -63 |
| A real propeller aircraft (3-193767) | -5 | -5 | -11 | -20 | -25 | -37 | -67 |
| Boots on concrete | -14 | -10 | -5 | -6 | -8 | -21 | -29 |
| Real steps in a factory hall (1-155858-D) | -19 | -12 | -7 | -4 | -5 | -16 | -19 |
| Boots on gravel | -14 | -11 | -5 | -7 | -8 | -12 | -16 |
| Real steps on gravel (4-117627) | -10 | -12 | -11 | -7 | -7 | -9 | -15 |
| Thunder, 1,300 m | -7 | -3 | -10 | -15 | -24 | -35 | -45 |
| Real thunder (1-24524-B) | -7 | -3 | -9 | -15 | -22 | -31 | -38 |

One real clip stands for each, and real ones differ among themselves by 5 to 10 dB, so this shows that ours are of the right kind and not that they are exact. Where each clip was recorded, and how far off, is not known.

# Propellers

`lib/propeller.cap`. Each blade pushes on the air and shoves it aside; both are added up by Ffowcs Williams and Hawkings's formula, near or far, standing or flying. `propeller_checks`:

- Far off and standing still it is Gutin's formula of 1936, worked out apart, to a thousandth.
- [NACA Technical Note 747](https://ntrs.nasa.gov/api/citations/19930081525/downloads/19930081525.pdf) (1940) listened to a real one: two blades 9.5 ft across, 1,700 turns a minute, 668 lb of pull. It heard 28.7 W in the first four beats, and its own sums for the push gave 12.3 and 11.3. Ours give 10.2 for the push and 18.4 with thickness, about 2 dB under what was heard. The width of its blades, 20 cm, is supposed.

From the seat most of the beat is not that sound at all but the blades' wakes slapping the canopy (`washes`), with the air rubbing along it (`rushing`), both dulled by the weight of the canopy (`behind_a_wall`). Supposed: that a canopy feels 3 parts in 10 of a wake, how much wakes sway, and how unevenly a blade pulls in front of a wing. Left out: the engine, its exhaust and gears, and the cabin's own echo. From outside a real aircraft therefore has more hiss and roar than ours.

# Footfalls on hard ground, and stones

`lib/footfall.cap`. A sole slaps the floor, and the stiffness and thickness of its rubber decide the pitch: 602 a second for the heel and 1,602 for the ball. Stones knock together for as long as Hertz says. The boot, how many stones move and how fast are supposed. Left out: leather, squeaks and the floor's own shaking. The very top is still 10 dB short on concrete.

# Rooms

`lib/room.cap` gives a plain room's answer to one clap, by mirrors. Its first echo comes when it must, and it dies away within 3 parts in 10 of Sabine's rule.

# Thunder

`lib/thunder.cap`. A channel crooked at every size, with branches and three to five strokes. How crooked it is and how strong each stroke is are drawn by lot. No hills or buildings send it back.

# Tyres and a stall, from the seat

`lib/wheels.cap`: a smooth runway's rumble through tyre, leg and hull; one tyre touching down, which slides for 55 thousandths of a second until it is spun up; and a stalled wing's torn air, which beats about 20 times a second. How long and how fast these go follows from the weight, the wheel and the speed. The hull's own pitches, the tyre and the rubber are supposed, and **none of the three has been compared with a real one**.

`programs/sounds_checks.cap` holds the last four against figures worked out by hand.
