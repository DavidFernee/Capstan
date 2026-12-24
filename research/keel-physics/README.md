# Keel physics

**Status:** experimental prototype, stage 1 of 6, stacked on #1226. Not a supported contract. Not for engineering, safety or operational use.

A physics engine for Keel, all of it Capstan, in whole numbers: no C, JavaScript, shader or outside library. The same input gives the same result, bit for bit. Stage 1 is rigid bodies: mass, inertia, attitude, pushes and twists, a fixed step, sloping ground with friction, and a first form of pin so that a pendulum can be hung.

![A ball, a cylinder and two blocks on a 20 degree slope](images/slope.jpg)

*Drawn by #1222's light-following renderer. The bodies are where the engine put them; the ramp and room are scenery.*

## Use it

```
World w=world(240);                                  // steps a second; 9.80665 m/s2 downwards
w.slope(turn_of(20,1),si(6,10));                     // 20 degrees, friction 0.6
Rigid b=solid_ball(si(1,1),si(1,10));                // 1 kg, 0.1 m in radius
b.put(0,si(2,10),0);  int i=w.add(b);
w.load();  w.run(720);                               // three seconds; allocates nothing
println($"{f_to(w.bodies[i].x(),1000)} mm");
```

`turn_of` is in `programs/trials.cap`. Everything is in SI units: `si(3,10)` is 0.3 metres, kilograms, seconds, newtons or radians, whichever the quantity takes.

| File | What it has |
|---|---|
| `lib/number` | The engine's number, 1/2^26 of a unit; its range; what may be multiplied by what |
| `lib/body` | `solid_ball`, `solid_block`, `solid_drum`; place, speed, spin; how a free body turns |
| `lib/world` | Slopes, pins, the step, energy and checksum |
| `lib/show` | Drawing. The engine does not use it |
| `programs/` | Checks, timing, scenes, film and stills |
| `VEHICLES.md` | The interface proposed for stage 4, for comment |

## Checked

After `make native`: `research/keel-physics/check.sh`, about a minute. 44 checks. For anything with a formula the tolerance, 100 parts in a million (ppm) at 240 steps a second, was fixed before the first run.

| What | Error against theory |
|---|---|
| Free fall for 3 s; range of a 30 m/s shot at 30, 45 and 60 degrees | under 1 ppm |
| Period of a 1 m pendulum let go at 5, 30, 90 and 150 degrees (exact elliptic formula) | -7, -10, -24, -28 ppm |
| The same at 60 and 120 steps a second | -388 and -97 ppm: a quarter for half the step, as the method should give |
| Double pendulum of rods, its slow and quick small swings | -5 and -26 ppm |
| Steepest slope a block stays on, friction 0.1 to 0.7 | low by 0.0005 to 0.003 degrees |
| Block sliding on 30 degrees, friction 0.3 | 11 ppm |
| Ball and cylinder rolling (5/7 and 2/3 of g sin) | under 1 ppm |
| Ball too steep to grip: speed, and spin gained | 1 and -5 ppm |
| Spinning drum's axis after 10 s of free precession | 2 millionths of a radian |
| Brick tumbling end for end for ten minutes | angular momentum the same to the last bit; energy strays 6 ppm and does not drift |
| Pendulum swinging for an hour | energy strays 64 ppm of m g l, no more in the last minute than the first |
| Block that should stay on a slope, one minute | does not move |
| 4 g marble and 60 tonne roller in one world | -1 and 1 ppm |
| 10 g pinned to 10 tonnes, spinning a minute | momentum changes by 0.00017 kg m/s |
| Same scene twice, 5,000 steps | same checksum |
| Native and C compiler back ends | the same output for every check, tried once by hand |
| 200 steps and 20,000 steps | the same number of bytes allocated |
| 3,000 m/s, past the engine's range | the program stops with an overflow report; it does not wrap |

### Where it is bad

- **A double pendulum let go high** turns at about 20 radians a second, and at 240 steps a second its energy strays by **3,056 ppm**. The first tolerance written for it was 1,000 ppm at 240 steps; it failed. It is under 1,000 at 480 (819). The check now asks for that, for no drift in ten minutes, and for the error to fall as the square of the step. Its error at 240 is reported, not hidden.
- **It is slow where things touch.** One core of a 2.3 GHz Xeon, slower of two runs:

| Bodies | Free flight, a step | On a slope, a step |
|---|---|---|
| 100 | 0.035 ms | 1.5 ms |
| 1,000 | 0.39 ms | 16.7 ms |
| 5,000 | 2.9 ms | **86.8 ms** |

  At 240 steps a second only about 250 touching bodies keep up with the clock. Nothing has been made fast yet; stage 2 must.
- **A scene that cannot be**, such as a rod pinned inside the ground, winds itself up until the program stops.

Two mistakes were found by the checks. The value of g typed into the tests was wrong by 5 ppm, which showed as an error in free fall that the method cannot have. And masses were first counted in units of the heaviest body, which overflowed with a marble beside a roller; each blow is now counted in units of the lighter body.

## How it works

- **The step** is RATTLE (Andersen 1983): half the push, move, half the push, with the pins and the ground satisfied at both ends. It is exact for a constant force and treats past and future alike, which is why energy does not drift.
- **Turning** keeps angular momentum, which nothing changes in free flight, and works out the rate of turn from it (Touma and Wisdom 1994; Dullweber, Leimkuhler and McLachlan 1997). Balls and anything with an axis of symmetry turn exactly, but for rounding.
- **Friction** is Coulomb's: one coefficient, the same moving and still.
- **Range.** `lib/number.cap` states it: speeds to 512 m/s, spin to 512 radians a second, bodies from 5 mm in radius, within 512 m of a slope's own point. The checks try the edges.

## Still crude

- **Bodies do not touch each other**, only slopes. Nothing bounces. Both are stage 2.
- Pins have no friction, limits or motors. Those are stage 3.
- No sleeping, no hulls, no height-field ground, no air.
- A drum standing on its end rests on eight points, not a circle.
- One friction coefficient for each slope, not for each pair of materials.
- Every size, mass and friction here is **assumed**, chosen for the test; none was measured.
- The film uses the quick renderer: shadows are stepped and the walls show faint smudges. The still is cleaner but is not mistakable for a photograph: no texture in the timber, no wear.
- In the film the double pendulum's "theory" is its energy at the start, since its path has no formula, and it is worked at 960 steps a second.
- Native x86-64 only. Nothing is proved in HOL, none of this is in CI, and the repository's full suite was not run.

## Pictures

`research/keel-physics/pictures.sh` draws 432 numbered PNG frames and the still, in about 15 minutes on two cores. ffmpeg, outside the product, can join them. [Keel's Acceptable Use Policy](../keel-k7/ACCEPTABLE-USE.md) applies. No weapons, ballistics against targets, blast or injury belong here.
