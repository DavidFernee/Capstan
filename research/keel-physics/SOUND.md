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

`lib/trodden.cap` works out the thud of ground under a foot, hoof or pad from the push, the area that bears and what the ground is made of (`research/keel-materials/lib/ground.cap`).

```
Thud t=thud(loess_(),area);                    // the ground; the area, m2
List<int> s=t.sounds(push,rate,samples,away);  // newtons sample by sample; metres. Pascals sample by sample
```

The ground is a deep, even, springy block under a round foot (Lysmer and Richart 1966): a spring, held back by the waves that run off into it. Those waves carry off so much more than is lost inside the ground that its own damping is left out. The sound is that of a small patch moving in a flat floor. It follows that softer ground thuds louder and lower for the same push.

| 5,000 N coming and going in 12 ms on 100 cm2, heard at 1 m | Sinks | Loudest | Figures |
|---|---|---|---|
| Firm loess | 0.13 mm | 0.033 Pa | measured at Beersheba, over the top 12 m |
| Loess trodden to dust | 1.06 mm | 0.27 Pa | **supposed** |
| Dry sand | 0.40 mm | 0.10 Pa | **supposed** |
| Rolled gravel | 0.19 mm | 0.049 Pa | **supposed** |
| Stony ground | 0.08 mm | 0.020 Pa | **supposed** |

What matters most is how fast a shake goes through the ground, and it was found for firm loess only. The rest are round guesses and `supposed` says so in the code. Eight checks in `programs/trodden_checks.cap` compare the arithmetic with the formulas by hand. **No real footfall has been compared.**

Only the thud is here: no crunch of stones, hiss of sand, clink of a shoe or echo. A foot that digs in loses energy that this does not count, so the loud soft grounds are probably too loud.

# Forces at touches

`lib/felt.cap` reads the newtons at every touch of a body after a step, for fingertips, feet and wheels. Eight checks in `programs/felt_checks.cap`: weight at rest, a stack, a slope, sliding, and 72 tonnes, each within 5 parts in a million of what it must be. A bounce is not counted; the engine settles it by itself.
