# Keel Football: a whole match

Two invented sides of twenty-one women play four quarters by the women's league's rules, and any stretch of it can be acted out by Keel's athletes.

```
Game g = game(SALTBUSH, HERONS, 160000, 141000, 7);  g.plays_on(0);  g.points(0);      // the ground's length and width, mm; 7 is the luck of the day
Player p = player(able_of(SALTBUSH, 7), new Temperament{ risk: 700, passes_first: 300, reads_play: 600, calm: 500, fierce: 800 });
```

- `game.cap` thinks the match out a tenth of a second at a time. Nobody runs faster, kicks further or lasts longer than her body and training allow (`training/able.cap`).
- What a player is like (`training/temper.cap`) is given when she is made. It changes what she chooses and never what she can do. Any sport can use it.
- `roam.cap`, on the legs of `lib/footwork.cap`, has somebody follow any path on planted feet, turning and slowing, with moves blended in.
- A tackle, a ruck contest or a contested mark in the match is played out from `../takes`, mirrored where she is caught from the other side, and both players are out of the game until they are up again.
- `match.cap` plays matches and tells them, `cast.cap` writes down what everybody does in a stretch of one, and `dressed.cap` puts bodies and clothes to that for a stadium to film (`research/keel-sport/programs/play.sh`). Thinking and drawing are separate programs because the compiler takes no program that does both.
- What the match asks of a player is only drawn as far as a body can do it: `cast.cap` puts every stance through `lib/doable.cap`, lets down whoever was left hanging between two moves, and keeps two who are not in a contest out of each other as they are drawn, elbows and knees too. `cast SEED FROM MANY 96` looks a stretch over with `lib/possible.cap`, and 95 the same stretch as it was asked for.
- `../training` puts the same players through what a team does at training, where faults show that a match hides.
- `whistles.sh` makes the sound of the umpires' whistles in a stretch of a match, for a listener anywhere in the ground: `research/keel-physics/lib/whistle.cap`, blown by an umpire's lungs, with the echo off the grass and the stands. Nothing is recorded.

## How it compares

Ten matches (7 to 11 and 107 to 111) come to about 54 points a side; the league's average is 43.9. A side handballs 92 times, tackles 79 times and enters its forward fifty 42 times.
How wide kicks go, how often a tackle holds and how often players handball were set by us to come near the league, so agreement there proves nothing.

## What a body can't do

Five stretches of six seconds, all forty-one people, looked over twenty-five times a second by `lib/possible.cap`:

| | As the match asks | As they are drawn |
|---|---|---|
| Through somebody they are not in a contest with | 27 times | 1 (45 mm) |
| Through themselves | 1,294 | 6 |
| A joint past where it stops | 108 | 4 |
| A foot that slides | 4 | 17 |
| Quicker, or fallen otherwise, than anybody can | 44 | 21 |

Feet slide more often because the hips are moved to put the rest right; that and the leaps at the ends of a contest are what is left to mend.

## Limits

- Contests are the same fifteen every time, worked out for two particular bodies and placed on whoever meets.
- `parted.cap` keeps the skins of two in contact out of each other, as `../match/apart.cap` does for a take. In the one tackle measured, 95 mm deep became 21 mm. It takes about five minutes for four seconds.
- An umpire has the ball in both hands at a stoppage and throws it, but is not seen to pick it up. A running bounce is acted only where nothing else is done with the ball within 1.2 seconds.
- Three players never meet in one tackle.
- How quickly somebody turns, how early a head goes round and how long moves take to blend are judged by eye.
