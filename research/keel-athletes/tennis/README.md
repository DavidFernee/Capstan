# Keel tennis

**Status:** research prototype, in Keel's athletes. Not a supported contract. Everybody in it is invented; no tournament's, sponsor's or maker's mark is on anything.

A court, a ball that flies and bounces, strings, eight strokes with the hand on the racquet as each wants it, a rally played by the rules, scoring, and Rod Laver Arena to play in. All Capstan.

![A forehand as the ball is met](images/forehand.jpg) ![A two-handed backhand](images/backhand.jpg) ![A serve](images/serve.jpg)

![The hand on the racquet for a forehand](images/grip.jpg)

![A rally in Rod Laver Arena at night, from behind the player](images/rally.jpg)

![The same moment from the main camera](images/rally-from-the-main-camera.jpg)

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

Feet first. Each is put down at a place on the court and stays there until it is lifted, and the hips, knees and ankles are worked out over it, so no foot slides. Somebody with more than a stride to go turns towards the ball, runs, and squares up again. In the rally they go between 1.2 and 5.8 m, at 4.5 m/s at most.

![Running to a wide ball](images/running.jpg)

## Use it

```java
Rally r=first_point();                      // seven strokes: r.shots, and r.wrong if a rule was broken
Movement m=stroke(FOREHAND_DRIVE);          // or left_handed(m), raised(m,mm), through_ball_
Moment w=r.stance(0,ms);                   // a player at any moment of the point, at a stroke or running
Actor q=actor(r,0,2000,10,paints());        // one of them made once, to be carried through the point: q.enter(camera,ms,true)
Act x=player_at(FOREHAND_DRIVE,paints());   // a player on a blue court, for the athletes' camera
```

- `programs/player_photo STROKE LATER SAMPLES WIDE [TURN]` photographs a player, or the hand on the racquet from close by. It takes minutes and up to 2 GB.
- `programs/run_photo STROKE PART SAMPLES WIDE` photographs a player on the way to a stroke of the rally.
- `programs/arena_photo CAMERA W H SAMPLES THRIFT [FROM TO [MINUTES [PLAYERS]]]` takes the arena from one of eight places. MINUTES 1140 and later is a night session under lamps. It takes 3 to 6 GB, so share a picture out between two at most on a 16 GB computer.
- `programs/moment.sh OUT.ppm MS CAMERA W H SAMPLES` takes the rally at a moment, with both players, the ball, the umpire and the ball crew. It writes each player to a file with the athletes (`programs/figure`) and everybody else once (`programs/crew`), then stands them in the arena. The main camera, 0, uses 12 GB with everybody in: on a 16 GB computer set CAPSTAN_MAX_HEAP=13300000000 for it. The crowd is Keel sport's; the first picture makes it, which takes a quarter of an hour.
- `programs/film.sh OUT.rgb FROM MANY RATE CAMERA W H SAMPLES` films a stretch of the rally. It makes the players for every frame first, about 20 seconds each. The camera stands still, so the arena is then drawn once for every 36 frames, and in each frame only the players, the ball and their shadows are drawn again.
- `programs/settle STROKE ROUNDS` moves a racquet's path until the wrist and elbow are easy with its grip.
- `check.sh` builds everything natively, needs no pictures, and runs the checks.

## What it does not do

- **One foot is always down.** Players run in quick steps, so nobody sprints flat out, slides or splits, and there is no split step in a rally. How quick the steps are and how the arms swing is supposed, not measured.
- **Clothes do not swing in a film.** `lib/cast` makes each player once and carries them by their bones, so cloth goes with the skin under it. A still is dressed afresh for its moment. Players are kept apart from each other but not checked against the net.
- **Players in a film throw hardly any shadow** under the lamps. Theirs are faint, and what is only a little darker than the empty court is taken for grain and left out. A still has them.
- **The umpire and the ball crew keep still.** Nobody follows the ball with their eyes or fetches one. `programs/crew_checks` holds them clear of the net, the chair, the benches and the wall by their bones, not by every fold of their clothes. The ball crew are all grown up, and there are no line judges because the Australian Open has called its lines by camera since 2021.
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

**Supposed**

- Every length and height of the arena, its roof opening and its lamps. It seats 14,496 here.
- The range allowed for the forehand's wrist, 20 to 60°: the sources say only that it stays laid back.
- How far up the handle a hand sits: its middle 57 mm from the butt, so that the little finger is by the end.
- How the palm lies across the handle, 40°, for every grip. At 25° a server had to bend the wrist 79° to put the strings square to the ball.
- How far the wrist may bend to the little finger on a serve, 30°, and that a smash is held to the serve's range.
