# Keel tennis

**Status:** research prototype, in Keel's athletes. Not a supported contract. Everybody in it is invented; no tournament's, sponsor's or maker's mark is on anything.

A court, a ball that flies and bounces, strings, eight strokes with the hand on the racquet as each wants it, a rally played by the rules, scoring, and Rod Laver Arena to play in. All Capstan.

![A forehand as the ball is met](images/forehand.jpg) ![A two-handed backhand](images/backhand.jpg) ![A serve](images/serve.jpg)

![The hand on the racquet for a forehand](images/grip.jpg)

![A rally in Rod Laver Arena at night, from behind the player](images/rally.jpg)

![The rally by day, the sun over half the court](images/rally-by-day.jpg)

![The same night from the main camera](images/rally-from-the-main-camera.jpg)

![The umpire in the high chair, and one of the ball crew kneeling by the net post](images/umpire.jpg)

## How each stroke is held

A handle has eight sides, 45 degrees each. `gripped_for_(stroke)` gives the grip of each hand, and the arm is worked out from it, so that the palm is on the side of the handle it should be on.

| Stroke | Grip | When the ball is met (woman of 1750 mm) |
|---|---|---|
| Forehand | semi-western | elbow bent 73°, wrist laid back 50° |
| Two-handed backhand | right hand continental, left hand semi-western | both elbows bent about 45° |
| Slice, volleys | continental | volleys: elbow bent 39° on the forehand, 32° on the backhand |
| Serve, smash | continental | serve: elbow bent 37°, wrist laid back 28° and 21° to the little finger; smash: 30°, 22° and 28° |

Both knees are bent between 41 and 56 degrees as the racquet starts forward, whatever the stroke. On the serve the front knee bends 53 degrees at most and the back knee 66 then; the published means are 64.5 and 67.4, with spreads of 9.7 and 16.4.

## How a player gets there

Their stroke over, a player goes back towards the middle of the baseline as far as there is time for, hops as the other one strikes, lands wide and low, and goes to the ball: sideways and facing the net if it is near, or hips turned and running if it is not. As the ball leaves for the other end they are already on their way back. Their heads follow the ball as far as a neck turns.

The hop leaves the ground within 5 ms of the other's stroke and lands 126 to 133 ms after it. In this rally they cover 0.2 to 4.7 m to a stroke, and no push is harder than 5.5 m/s². They go while the arms are still finishing, and take the racquet back on the way.

Feet come first. Each is put down at a place on the court and stays there until it is lifted, and the hips, knees and ankles are worked out over it, so no foot slides. How long a foot is down at a run, how it rolls and how the hips rise and fall is Keel athletes' own footwork (`../lib/gait.cap`).

![Setting off to a wide ball, in a dress that swings](images/running.jpg) ![The hop as the other one strikes](images/hop.jpg)

## Training

A rally hides how somebody moves behind the ball. So the player is put through what players do at training, alone, with a coach's hand feeding the balls (`lib/drills`), and every drill is looked over a hundredth of a second at a time.

| Drill | What it asks | Ours | Measured |
|---|---|---|---|
| Side to side | 4 strokes, forehand and backhand by turns | 14.8 m | 19 ± 3 m |
| The cross | 6 strokes, corner to corner, deep and short | 27.0 m | 31 ± 4 m |
| Inside out | 3 forehands, back to the backhand corner between them | 8.7 m | 27 ± 2 m |
| In to the net | an approach and two volleys | 6.8 m | |
| Overheads | 3 lobs, from the net | 8.3 m | |
| Serves at targets | wide, at the body and down the middle, from both sides | all within 11 mm | |
| The ladder | both feet in each of ten boxes | 300 ms a box | |
| The spider run | from the baseline to five marks and back, 54.9 m | 15.7 s and 17.2 s | |

It showed what the rally had not: a stroke has to run over into the running, or the change of direction asks for more push than shoes give; with time to spare people stand and wait and do not march on the spot; they go back under a lob side on; and the last two feet of a run wait until the body is near enough to stand over them. ![A smash in the overheads drill, just before the ball is met](images/smash.jpg)

Feet bend at the toes: a heel that comes up leaves them flat on the court, and they let go as the foot leaves it. A foot that has to come down at full stretch points its toes before it is there. Everybody on court is a different person (`lib/who`, `lib/player`).

In every drill with a ball every ball is played in time and goes in, nobody pushes harder than 9.5 m/s², and nothing is left that a body cannot do.

The spider run is run by the athletes' shared footwork, and its turns straight back still whip the head and thighs round too fast. `programs/agility_checks` counts those, 27 in two runs, and the count may only come down.

## Nothing a body cannot do

Whatever a stroke or a run asks for, a player is drawn as `lib/able` gives it back, and from nowhere else. First every foot is made to stay where it is put: where a stroke would have skated it from one place to the next, it is lifted, one foot at a time, and put down where the stroke wants it. A foot that swings past the leg that is stood on goes round it, a heel comes up before an ankle folds too far, and a knee comes in before a hip turns too far. Then Keel athletes' `lib/doable` puts right whatever is left: no joint past where it stops, none faster than has been measured, no arm or leg through the same body.

`programs/able_checks` looks at the result with `lib/possible`, every hundredth of a second, in every stroke by itself and in both players through the whole point: it finds nothing a body cannot do, the hand is where the ball is met to within 15 mm, and the racquet goes through nobody. `programs/crew_checks` does the same for the umpire and the ball crew.

## The umpire and the ball crew

Everybody watches the ball. The umpire turns from the high chair, and once the point is over the nearest of the four at the back runs to the ball, bends over the front foot and picks it up as it rolls. `work(rally)` works that out from where the ball goes.

![One of the ball crew picking up the ball](images/fetching.jpg)

## Use it

```java
Rally r=first_point();                      // seven strokes: r.shots, and r.wrong if a rule was broken
Movement m=stroke(FOREHAND_DRIVE);          // or left_handed(m), raised(m,mm), through_ball_
Moment w=r.stance(0,ms);                   // a player at any moment of the point, at a stroke or running
Able e=able_player(r,0);                    // the same as near as a body can do it, which is what is drawn: e.at(ms)
Work k=work(r);                             // the umpire and the ball crew through the same point: k.at(i,ms), k.ball(ms)
Athlete a=player_like(IN_WHITE,paints());   // a player as a person, with the body the strokes were worked out for, and a face, skin and hair that belong together
```

- `programs/acting` works out what a player does, by the bones, and writes it down: `acting 0 STROKE LATER` at a stroke, `acting 1 STROKE PART` running to one of the rally's, `acting 2 WHO MS` at a moment of the point, `acting 3 DRILL MS` at training. Each holds the half second before, for the clothes to swing through. Drawing is for other programs (`lib/told` is the file between them), because working a rally out and drawing people are together more than the compiler takes.
- `programs/crew WHICH FROM EVERY MANY` writes down the umpire or one of the ball crew in the same way.
- `programs/photo FILE SAMPLES WIDE [TURN]` photographs what `acting` wrote, or the hand on the racquet from close by. The player wears a dress or a shirt cut, hung and swung as cloth by [Keel cloth](../../keel-cloth/README.md) (`lib/kit`), a sixtieth of a second at a time. It takes several minutes and up to 5 GB.
- `programs/arena_photo CAMERA W H SAMPLES THRIFT [FROM TO [MINUTES [PLAYERS]]]` takes the arena from one of nine places. MINUTES 1140 and later is a night session under lamps. It takes 3 to 6 GB, so share a picture out between two at most on a 16 GB computer.
- `programs/moment.sh OUT.ppm MS CAMERA W H SAMPLES` takes the rally at a moment, with both players, the ball, the umpire and the ball crew. It writes each player (`programs/acting`, then `programs/figure`) and each of the crew (`programs/crew`, then `programs/figure`) to a file with the athletes, then stands them in the arena. The main camera, 0, uses 12 GB with everybody in: on a 16 GB computer set CAPSTAN_MAX_HEAP=13300000000 for it. The crowd is Keel sport's; the first picture makes it, which takes a quarter of an hour.
- `programs/film.sh OUT.rgb FROM MANY RATE CAMERA W H SAMPLES` films a stretch of the rally. It makes everybody for every frame first, about 20 seconds each. The camera stands still, so the arena is then drawn once for every 36 frames, and in each frame only the people, the ball and their shadows are drawn again.
- `programs/drilled` prints what each drill asks for; `drilled WHICH FROM EVERY MANY` the joints at those moments, to be drawn as a chart.
- `programs/settle STROKE ROUNDS` moves a racquet's path until the wrist and elbow are easy with its grip.
- `check.sh` builds everything natively, needs no pictures, and runs the checks.

## What it does not do

- **The inside out drill is short.** The measured players ran round a cone between forehands; ours take three forehands from nearly the same place.
- **Nobody slides into a ball or lunges for one**, and how the arms swing at a run is supposed, not measured.
- **Clothes hang and swing as cloth in stills only** (`lib/kit`). In films everybody wears the athletes' older kit.
- **Clothes do not swing in a film.** `lib/actor` makes each player once and carries them by their bones, so cloth goes with the skin under it. A still is dressed afresh for its moment. Players are kept apart from each other but not checked against the net.
- **The ball crew** are held clear of the net, the chair, the benches and the wall by their bones, not by every fold of their clothes. Those by the net stay on one knee, and nobody throws a ball back. They are all grown up, and there are no line judges because the Australian Open has called its lines by camera since 2021.
- **The wrist on the forehand volley** is bent 54° from straight as the ball is met; published volleys have 16 to 23. It is no check, because it would fail.
- The racquet's shaft and whole frame are checked against the head, trunk, legs and the arms, each taken as a round bar. They are not in Keel's physics engine yet, which now holds that nothing goes through anything; clothes are not checked.
- Strokes are technique only. Nothing here says how good a player is or how fast they are able to swing.

## Where the numbers come from

**Published**

- Court, net and lines: ITF *Rules of Tennis* 2026.
- Grips: [Wikipedia, Grip (tennis)](https://en.wikipedia.org/wiki/Grip_(tennis)); [Tennis, A Grip on Your Game](https://www.tennis.com/news/articles/grip-guide-a-grip-on-your-game).
- Forehand: elbow bent about 50° with an eastern and 80° with a western grip at impact (Elliott and others, 1989 and 1997, in [PMC3761830](https://pmc.ncbi.nlm.nih.gov/articles/PMC3761830/)).
- Serve: front knee 64.5 ± 9.7°, back knee 67.4 ± 16.4°, elbow at impact 30.1 ± 15.9°, wrist laid back at impact between 5 and 29° on average in the studies it gathers ([PMC11260724](https://pmc.ncbi.nlm.nih.gov/articles/PMC11260724/)).
- Volleys: elbow 132 to 160° between its bones at impact ([table 5](https://ojs.ub.uni-konstanz.de/cpa/article/view/1922/1790)).
- The arena: 14,820 seats, rows, architects, dates and the umpire's side (Wikipedia, Austadiums, seating plans).

- The hop: experts returning serves leave the ground 5 ms after the server strikes, land at 133 ms and move sideways at 177 (Navia and others, 2022, [10.1080/02640414.2021.1976484](https://doi.org/10.1080/02640414.2021.1976484)). Players go through it at 0.7 to 1.66 m/s in baseline play and make one before 83 strokes in 100 (Filipčič and others, 2017, [10.1515/hukin-2017-0011](https://doi.org/10.1515/hukin-2017-0011)). Both according to PubMed, and read as abstracts.

- Drills: distances of the centre of mass of ten players aged 17 ± 2 (Björklund and others, 2020, [10.3389/fspor.2020.00092](https://doi.org/10.3389/fspor.2020.00092), according to PubMed).

**Supposed**

- Every length and height of the arena, its roof opening and its lamps. It seats 14,496 here.
- The range allowed for the forehand's wrist, 20 to 60°: the sources say only that it stays laid back.
- How far up the handle a hand sits: its middle 57 mm from the butt, so that the little finger is by the end.
- How the palm lies across the handle, 40°, for every grip. At 25° a server had to bend the wrist 79° to put the strings square to the ball.
- How far the wrist may bend to the little finger on a serve, 30°, and that a smash is held to the serve's range.
- The hardest a player pushes off on a hard court, 9.5 m/s², which the drills are held to; how the drills not in that study are set out; the ladder's boxes, 450 mm.
- That somebody slower than 1.9 m/s goes sideways and faster turns and runs; how low they are; that steps between strokes come every quarter of a second.
- How the one who fetches the ball sets off 0.7 s after its first bounce, and how long bending and rising take; that the wall behind the court gives the ball back half of its speed.
