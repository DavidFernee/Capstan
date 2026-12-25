# Keel ball

**Status:** research prototype, stacked on #1312 (hands). Simulation only. Not a supported contract.

Bouncing a basketball, bouncing an Australian football on the run, and bowling a cricket ball. Each is done twice: by a living hand moved by muscle ([keel-hands](../keel-hands/README.md)) and by a robot hand moved by motors. All Capstan. No recorded movement was used.

| Skill | Person's hand | Robot's hand |
|---|---|---|
| Basketball, on the spot for 8 s | 14 bounces, none lost, 270 ms in the hand | 14 bounces, none lost, 178 ms in the hand |
| Football, running at 3 m/s | learnt in 2 tries, then 10 catches in 12 varied throws | 9 tries, then 10 in 12 |
| Football, running at 4 m/s | 5 tries, then 8 in 12 | 6 tries, then 11 in 12 |
| Cricket, one fast ball | 34.5 m/s, pitching 6.8 m short of the stumps, seam spinning back at 107 rad/s | 34.3 m/s, 6.9 m, 133 rad/s |

## Use it

```sh
research/keel-ball/check.sh                                      # builds, and checks 38 things in about five minutes
research/keel-ball/build/skill cricket robot say                 # what happened, and how hard each arm joint worked
research/keel-ball/build/skill cricket robot record > ball.txt   # every joint, push and place, for training
```

`skill basketball|football|cricket person|robot say|record`

Recordings use the row format of [keel-hands](../keel-hands/lib/recording.cap), so one reader takes both. `lib/record` adds rows for the ball, the arm and where each part of the hand pushes.

## How it works

1. **The ball** (`lib/balls`) has its real size and weight. It flattens, rubs, spins, drags in the air and bounces. The football is oval, so where its nose points decides which way it comes back.
2. **The arm** (`lib/arm`) is a chain of links. A joint turns only as hard and as fast as its limits, and what it cannot do does not happen.
3. **The hand** (`lib/held`) feels the ball through its own skin or rubber. Nothing else holds the ball. What the ball does to the hand, the arm feels.
4. **The skill** (`lib/dribble`, `lib/oval`, `lib/bowl`) says where the hand should be and when, from where the ball is.

**Practice.** The football throw is planned by throwing the ball alone a few hundred times. The hands then try it, and what went wrong goes into the next try. The two cricket grips came from a search over a few hundred tries, outside this repository; `delivery_for` holds what it found.

**Catching the football.** Hands above and below the turning ball had it kicked out of them. Taken from either side, palms in, it does not kick. The hands go down with the ball until both have hold of it, and only then slow it: hands that began to slow it at the first touch were left behind.
It is met deep in the palm, by firm hands that wait close. Those settings came from trying badly thrown balls against a dozen others.

**A throw to rely on.** The throw that is practised is one that still comes back with its nose two degrees out either way. It is no harder than about four and a half metres a second: thrown harder, the ball leaves the hand turning, and never twice alike.

## What a robot needs beyond hands

The most each joint gave in these runs. A joint marked * reached the limit it was given, so a real one may want more.

| Skill | Joint | Turning force | Speed | Power |
|---|---|---|---|---|
| Basketball | shoulder | 120 N m * | 690°/s | 1.4 kW |
| | elbow | 90 N m * | 1,620°/s | 0.7 kW |
| Football | shoulder | 120 N m * | 1,020°/s | 1.5 kW |
| | elbow | 90 N m * | 2,250°/s | 0.6 kW |
| Cricket | trunk | 400 N m * | 460°/s | 2.7 kW |
| | shoulder | 160 N m * | 1,630°/s | 3.6 kW |
| | elbow | 90 N m * | 1,070°/s | 1.3 kW |

For the football it also needs a forearm that rolls a quarter turn at up to 700°/s, a wrist, and a body that can lean and stoop 40 cm. For cricket it needs legs or a base that runs at 5.8 m/s and loses 2.2 m/s of it in a tenth of a second when the front foot lands.

## Limits

- **The robot is not a real one.** Every motor figure is assumed. Its hand has the joints of a human hand, which few robots have. It is not the hand in `keel-robot`, which has no thumb, palm, wrist or arm yet.
- **Arms move in one upright plane**, with a slide to the side. The turn of a bowler's shoulders is left out, and so is swing from the seam.
- **Legs are not simulated.** How the hips move is given.
- **The person's bowling is touchy.** With the ball 2 mm out of place in the fingers, two of four deliveries were full tosses. The robot's stayed within 10 cm of its length.
- **The football is one bounce**, not a run of them. Neither hand catches every try, and it was tried only at 3 and 4 m/s.
- **The robot holds the basketball for less time** than any player measured.
- **The player sees the ball perfectly.** A camera would not.
- **Nothing here is safe to run on a machine.** These are demands on a robot, not commands for one.

Where the numbers are from: [SOURCES.md](SOURCES.md).
