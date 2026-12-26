# Keel robot

**Status:** first research prototype, built on Keel physics stage 3 (from #1237, now carried by #1333). **Simulation only.** It connects to no real robot and must not be used with one. Every size, weight and limit is assumed; none comes from a standard, a data sheet or a measurement.

A robot hand that plays the right hand of bars 1 and 2 of Chopin's op. 10 no. 1 from the same notes and fingering as #1312's animated hands, and a robot with two such hands, the left playing the same an octave lower. All Capstan, in Keel's own physics engine.

![The robot's two hands at the keys](images/playing.png)

## How a movement reaches a motor

| Step | File | What it does |
|---|---|---|
| 1. Movement | [`keel-movement`](../keel-movement/README.md) | What to touch, when and how hard. Shared with the animated hands |
| 2. Rehearsal | `lib/plan` | Works out every joint at every step, before anything moves, and refuses with a reason if any limit would be passed |
| 3. Player | `lib/player` | Asks for each step of the plan. It can order and stop, but not restart |
| 4. Guard | `lib/guard` | Holds every order to the limits, watches what really happens, and stops the robot. Only it can reach the motors |

`lib/frame` has the robot's shape and limits: a carriage on a rail and five fingers of three motors each, 16 joints. A second hand is a second carriage on the same rail, under the same guard. `lib/keyboard` has the keys and the notes.

## Safety is part of the types

The aim is that an unsafe program cannot be written, not that it is caught. These are refused by the compiler, and `refused/` holds a program for each:

- moving a motor without going through the guard, or after a stop;
- raising a limit;
- playing a plan that was not rehearsed, or rehearsing a movement that was not checked;
- starting again without the operator's key, or making a key.

The guard gives its key out once, to whoever sets the robot up, and a stop stays until that key is used.

While it runs, the guard stops the robot for: a stop asked for by anybody, no order for 25 ms, a joint too fast, a joint out of range, a joint not where it was told to be for 30 ms, more than 8 N on a fingertip, or more than 1 N against the side of a finger. It also slows a finger, along its own path, whenever it could not otherwise stop short of its neighbour or of the bed under the keys. Stopped, it brakes and then goes slack enough to be pushed away.

**Gaps still open.**

- **A knock can still peak above 8 N for an instant.** The hand now stops at the first touch, but these fingertips are rigid and the engine has no soft contact. A soft cover would spread the blow.
- Fingers that have sunk between the keys can be pushed together by them, though not by an order.
- Whoever builds the simulated world can still reach the motors through it; on a robot that is the kernel's to prevent.
- Handing the operator's key to the driving program is still possible.
- The guard is a program, and a real robot also needs a stop and limits in hardware.

## Checked

`research/keel-robot/check.sh`, after `make native`, about two minutes on four cores:

| What | Result |
|---|---|
| Bars 1 and 2 at 44 beats a minute | 31 of 31 notes, no others, none more than 2 ms out |
| Asked to hold keys with 1.5 N | 1.50 N |
| Most felt by a fingertip while playing | 2.2 N |
| The same at 88 and at 176 beats a minute | Refused before moving: the rail would have to change speed at 138 and 279 percent of its limit |
| Both hands, the left an octave lower | 62 of 62 notes, no others, none more than 2 ms out; the carriages no nearer than 29 mm |
| Both hands sent through each other at 0.6 m/s, every finger wild | They never touch |
| A post in the right hand's way | The left hand stops too, in 52 ms and 2 mm. One key starts both |
| 9 N, a key out of reach, both hands in one place, the palm, a sideways push | Refused before moving |
| Stopped by hand at 70 percent of a joint's top speed | Still in 20 ms, after 4 mm, though orders kept coming |
| Orders stop coming | Stops after 27 ms |
| A post in the way | Stops 2 ms after the first touch. It pushed with 3.7 N over 8 ms, **but one 2 ms step reached 9.9 N** |
| A kilogram dropped on a finger | Stops |
| Two seconds or more of wild orders to every joint, twice in the air and twice at the keys | No joint passed 101 percent of its limit or its buffers. In the air no two fingers touched; at the keys, in one run, two were pushed together |
| A finger pushed past its range while stopped | The operator can start it again, and it comes back in |
| The same run twice | The same to the last bit |

## What the animated hands taught it, and what did not carry over

- **Carried over:** the notes, fingering and timing; the hand travelling between notes and never leaping; a finger holding on until its reach runs out.
- **Did not:** joint angles, muscles and the thumb passing under. This robot has no thumb: its first finger is a finger like the others.
- **Worse than the hands:** it has no wrist and no forearm. It holds each key 176 ms of 340, so it does not play legato. The study has no black keys in these bars, and the keyboard here has none.

**The engine.** Fingers driven into each other once made the physics engine stop with an overflow. The guard no longer lets an order do that, and the physics and materials thread sent a fix, which is in this pull request (`keel-physics`: `body`, `joint`, `solve`).

**Mistakes on the way.** A held key was first pressed with 2.3 N when 1.5 was asked: aiming at a place below a key that grips the fingertip set the finger's two motors against each other. The knuckles were first so light that the engine's motors shook; the motors now sit behind them, as they would. And a joint pushed just past its range could never be started again, which a check of wild orders had been hiding: it was stopped nearly all the time it claimed to be running. A finger letting go was swept against the side of the next key with nearly 8 N, unnoticed until the guard could feel a push from the side; now it lifts clear first.

## What comes next

A skill is finished only when both the animated hands and the robot hands can do it (David, 25 December 2026).

| Order | Skill | What it needs that is not here |
|---|---|---|
| 1 | A wider hand, for the study's own left hand | This one spans about 11 cm and an octave is 16. The left hand here plays the right hand's notes, which is not what Chopin wrote |
| 2 | Concertina | A wrist and forearm; presses in any direction; moving tracks. #1312 has a tune ready as a checked movement (`shanty_asked`) |
| 3 | Ropes: grip, haul, tie | An opposed thumb, a palm, friction by material, and a limit on pull. `keel-k7`'s rope hangs and pulls but does not wrap or knot |
| 4 | Cooking and preparing vegetables | Tools. See knives, below |
| 5 | Construction work | Arms, heavy loads, impact and vibration |
| - | Ball skills, in `keel-ball` | A thumb, a wrist, a palm and a fast arm, whose figures #1373 has; contact sensed within a millisecond |

**Knives.** A blade's force and speed limits cannot be the hand's. A knife should be a tool with its own lower limits, a zone it may not leave, and a rule that the holding hand stays out of its path. A stop must keep hold of it: a robot that goes limp would drop it.

## What it needs from the rest of Capstan

- **From Schooner (#1359):** its motion gate should replace this guard's limits and stop, so that there is one of them. It is a separate program from the player, as this guard cannot be.
- **From actors:** the player and guard as separate actors, bounded messages where the newest order replaces the last, a stop that goes ahead of everything waiting, a deadline each cycle, and no pause for collecting garbage in the guard. The guard already runs without actors.
- **From the physics engine:** a motor that feels the whole chain it turns, friction by pair of materials, and soft fingertips. Contact force as a reading has since been written (`felt.cap`, #1358).

[Keel's Acceptable Use Policy](../keel-k7/ACCEPTABLE-USE.md) applies. The notes are from the first French edition as encoded by the Fryderyk Chopin Institute (CC BY 4.0), taken from #1312.
