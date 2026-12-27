# Keel ball

**Status:** research prototype, stacked on #1312 (hands). Simulation only. Not a supported contract.

Bouncing a basketball, bouncing an Australian football on the run, handballing it, marking it overhead, kicking a drop punt, and bowling a cricket ball. Each is done twice: by a living hand moved by muscle ([keel-hands](../keel-hands/README.md)) and by a robot hand moved by motors. All Capstan. No recorded movement was used.

| Skill | Person's hand | Robot's hand |
|---|---|---|
| Basketball, for 8 s | 15 bounces, none lost, 240 ms in the hand | 15 bounces, none lost, 174 ms in the hand |
| Football, running at 3 m/s | learnt in 7 tries, then 12 catches in 12 varied throws | 7 tries, then 12 in 12 |
| Football, running at 4 m/s | 6 tries, then 11 in 12 | 6 tries, then 12 in 12 |
| Handball to a team-mate 6 m away | learnt in 6 rounds of eight, then 12 of 12 can be taken, 17 cm low on the whole; ball at 8.2 m/s | 5 rounds, then 12 of 12; 8.5 m/s |
| Overhead mark, 12 varied balls | 10 held with the ball arriving at 9 m/s, 12 at 11.5 | 12 held at 10.5 m/s, and 12 at 13 |
| Drop punt from the hands, running at 3 m/s | boot 18.3 m/s, ball 24.2, carries 33 m | 18.2, 23.4, 31 m |
| That same kick marked by a second player | 8 of 8 at 33 m, and at 23 m | 8 of 8 at 31 m, and at 21 m |
| Cricket, one fast ball | 32.7 m/s, pitching 6.9 m short of the stumps, seam spinning back at 83 rad/s | 33.3 m/s, 7.1 m, 132 rad/s |

## Use it

```sh
research/keel-ball/check.sh                                      # builds, checks 82 things and runs the training drills, in about 25 minutes
research/keel-ball/build/skill cricket robot say                 # what happened, and how hard each arm joint worked
research/keel-ball/build/skill cricket robot record > ball.txt   # every joint, push and place, for training
```

`skill basketball|football|handball|mark|kick|cricket person|robot say|record`

Recordings use the row format of [keel-hands](../keel-hands/lib/recording.cap), so one reader takes both. `lib/record` adds rows for the ball, the arm and where each part of the hand pushes.

## Training

`training basketball|bounce|handball|mark|bowl person|robot START` puts a skill through the drills a player does. It finds what one good try hides. START picks a slightly different beginning.

| Drill | Before | Now |
|---|---|---|
| Basketball: waist, knee and chest high, pounded hard, a soft ball, knocked about, a minute without a stop | lost in 7 of 14 | not lost from two beginnings, nor in the minute. In harder trials the person lost one hard-pounded start in ten |
| Mark, a person, ball at 8, 17 and 20 m/s | 7, 3 and 0 of 12 | 12, 12 and 8 of 12 |
| Mark, a robot, at 17 and 20 m/s | 12 and 7 of 12 | 12 and 12 of 12 |
| Bounce, a person running at 5 and 6 m/s | 4 and 0 of 12 | 8 and 9 of 12 |
| Bounce, a robot running at 2 and 6 m/s | 7 and 1 of 12 | 9 and 12 of 12 |
| Handball | one distance, 6 m | 3 to 6 m, a robot 7, and high over a tackler's arms |
| Bowling | one ball | to a chosen length: yorker, full, good, short |

**Whose hand.** Since 27 December 2026 Keel's hands have fingers and palms as long as people are measured to have: longer fingers, a palm about 5 mm shorter. Every skill here is done with those. Bowling needed a new grip, found by a search of several hundred, because the old one let no ball go. The handball showed a fault the earlier hand had too: the ball was never at rest. It rolled about 5 cm across the palm while the fist was on its way. The fingers now curl just far enough that it settles in one place and lies nearly still from any start.

What it taught:

- **The dribble** steps after a ball that gets away, stays over it, meets a short one lower, puts each push right by the last, and puts less behind a ball that is already going down fast enough.
- **The mark** snatched back faster than arms can. The hands now go back at 3.5 m/s at most, open wide for a slow ball and close in for a fast one, and go with it if it slips forward.
- **The bounce** needs the upper hand further behind the ball the faster the run, a longer push at a fast one, and a grip of 60 N to stop it.
- **The handball** goes further when the fist lands lower on the ball, as far as it can without touching the holding hand. That hand was hit by up to 2 cm at distances nobody had tried.
- **The bowler** changes length by how long the arm takes: about 45 cm for each thousandth of a second.

## How it works

1. **The ball** (`lib/balls`) has its real size and weight. It flattens, rubs, spins, drags in the air and bounces. The football is oval, so where its nose points decides which way it comes back.
2. **The arm** (`lib/arm`) is a chain of links. A joint turns only as hard and as fast as its limits, and what it cannot do does not happen.
3. **The hand** (`lib/held`) feels the ball through its own skin or rubber. Nothing else holds the ball. What the ball does to the hand, the arm feels.
4. **The skill** (`lib/dribble`, `lib/oval`, `lib/fist`, `lib/mark`, `lib/kick`, `lib/bowl`) says where the hand should be and when, from where the ball is.

**Practice.** The football throw is planned by throwing the ball alone a few hundred times. The hands then try it, and what went wrong goes into the next try. The two cricket grips came from a search over a few hundred tries, outside this repository; `delivery_for` holds what it found.

**Catching the football.** Hands above and below the turning ball had it kicked out of them. Taken from either side, palms in, it does not kick. The hands go down with the ball until both have hold of it, and only then slow it: hands that began to slow it at the first touch were left behind.
It is met deep in the palm, by firm hands that wait close. Those settings came from trying badly thrown balls against a dozen others.

**A throw to rely on.** The throw that is practised is one that still comes back with its nose two degrees out either way. It is no harder than about four and a half metres a second: thrown harder, the ball leaves the hand turning, and never twice alike.

**The handball.** The ball sits on the palm and the clenched fist of the other hand strikes its end, for about 20 thousandths of a second. The fist swings round the shoulder and then goes straight on at the target: when it kept curling upwards it dragged the ball for twice as long.
It lines up on where the ball is, not on where it should be. Practice sets how steeply the fist rises and how much it goes across, from where eight handballs went on the whole.
On the living palm the ball's nose sinks, so a person holds it flatter (20 degrees) than the robot (30) and strikes lower on it. The fist is measured against the holding hand all the way through, and never touches it.

**The mark.** The hands go to where the ball is seen to be coming, palms in a V round the back of it and facing the way it is coming, and are already moving back at a third of its speed, or 3.5 m/s if that is less, when it lands. They go with it for nine thousandths of a second, then squeeze and stop it.
Two things lost the ball: a V too flat (it bounced off the palms) or too deep (it went between them), and squeezing on after it had stopped, which pushed it out in front. So the hands then ease off and turn to face each other.

**The kick.** Two hands let the ball go at hip height and get out of the way. The leg comes through, and the top of the boot meets the lower end of the ball 0.37 s later. Practice moves the hands until the ball is within a few millimetres and a couple of degrees of right when the boot gets there.
How fast the ball leaves is not put in. It follows from the air in the ball (69 kPa, from the Laws) and the weight of the leg, and can be held against people:

| | Here | Measured |
|---|---|---|
| Ball speed over boot speed | 1.29 to 1.35 | 1.31 ± 0.11, twelve elite women |
| Ball speed for an 18 m/s boot | 23.6 to 24.2 m/s | 24.7 ± 1.4, the same women |
| Time on the boot | 10 to 12 ms | 12.1 ms, men's punts |

**A kick that is marked.** `marks_it` puts a second player under that ball. It arrives at 13 to 14 m/s, falling at up to 28 degrees. Palms that faced straight ahead lost nearly all of the long ones.

## What a robot needs beyond hands

The most each joint gave in these runs. A joint marked * reached the limit it was given, so a real one may want more.

| Skill | Joint | Turning force | Speed | Power |
|---|---|---|---|---|
| Basketball | shoulder | 120 N m * | 710°/s | 1.4 kW |
| | elbow | 84 N m | 1,750°/s | 0.7 kW |
| Football | shoulder | 120 N m * | 1,020°/s | 1.5 kW |
| | elbow | 90 N m * | 2,250°/s | 0.6 kW |
| Handball | shoulder | 120 N m * | 1,400°/s | 1.2 kW |
| | elbow | 90 N m * | 1,750°/s | 0.5 kW |
| Mark | shoulder | 120 N m * | 370°/s | 0.4 kW |
| | elbow | 90 N m * | 1,090°/s | 1.2 kW |
| Kick | hip | 300 N m * | 340°/s | 1.6 kW |
| | knee | 250 N m * | 1,360°/s | 4.1 kW |
| Cricket | trunk | 400 N m * | 460°/s | 2.7 kW |
| | shoulder | 160 N m * | 1,630°/s | 3.6 kW |
| | elbow | 90 N m * | 1,070°/s | 1.3 kW |

For the football it also needs a forearm that rolls a quarter turn at up to 700°/s, a wrist, and a body that can lean and stoop 40 cm. For cricket it needs legs or a base that runs at 5.8 m/s and loses 2.2 m/s of it in a tenth of a second when the front foot lands.

## Limits

- **The robot is not a real one.** Every motor figure is assumed. Its hand has the joints of a human hand, which few robots have. It is not the hand in `keel-robot`, which has no thumb, palm, wrist or arm yet.
- **Arms move in one upright plane**, with a slide to the side. The turn of a bowler's shoulders is left out, and so is swing from the seam.
- **Legs are not simulated.** How the hips move is given.
- **The person's bowling is touchy.** With the ball 2 mm out of place in the fingers, one of six deliveries was a full toss and two pitched more than 2 m short of where they were meant to. The robot's stayed within 10 cm of its length.
- **The football is one bounce**, not a run of them. Neither hand catches every try.
- **The handball mostly tumbles forwards.** Whether good players' handballs turn that way was not found in a source. It is done standing still, and nobody catches it at the other end yet. At the fist speeds measured in players a person's reaches a team-mate 6 m away and a robot's 7; at 10 m neither got there on the full.
- **Marks faster than about 20 m/s beat the person's hands**, which feel up to 2,000 N for a moment. The marker stands still, already in the right place, with nobody else in the contest; contests are in [Keel Football](../keel-athletes/football/README.md), where the hold is given.
- **The kick is one swing of the leg** in one upright plane, from hips that glide at a steady height. Where the leg goes is given and its strength is assumed. The boot is a flat plate, and the foot does not bend at the ankle.
- **The hands are a man's size** in every skill here. A woman's have not been tried.
- **Pushed up fast, the basketball can run away with the person** for a few seconds: bounced hard and quick, up to 4 m off, before it settles.
- **The robot holds the basketball for less time** than any player measured.
- **The player sees the ball perfectly.** A camera would not.
- **Nothing here is safe to run on a machine.** These are demands on a robot, not commands for one.

Where the numbers are from: [SOURCES.md](SOURCES.md).
