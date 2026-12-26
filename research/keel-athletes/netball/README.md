# Keel netball

Netball in Capstan: a court, a ball and two posts that behave, the rules, fourteen people who can do only what their training lets them, and a match that comes out of it. No C compiler, no other language, no recorded motion.

It is the women's game, to the World Netball rules of 2024. Both sides are invented; nobody here is a real player, and no club, competition or sponsor is shown.

```
research/keel-athletes/netball/check.sh        # after `make native`: builds everything and runs every check
```

| File | What it holds |
|---|---|
| `lib/court.cap` | the court, its lines, and where each of the seven positions may be |
| `lib/goal.cap` | the ball, the post, the ring and the net, and how the ball comes off them |
| `lib/laws.cap` | an umpire: footwork, three seconds, offside, obstruction, contact, over a third, out, centre passes, and what is given for each |
| `lib/squad.cap` | the players: heights by position, bodies and abilities from their weeks of training |
| `lib/match.cap` | a match between two sevens, every pass and shot thrown through the air and the ring |
| `lib/moves.cap` | what a body does: four passes, a leaping catch with a landing and a pivot, a shot, and arms over a shot |
| `lib/play.cap` | a feed into the circle, worked out whole: four women, one ball, a defended shot |
| `lib/team.cap` | the same women as they are drawn, with their positions front and back |
| `venues/arena.cap` | a netball floor, posts, rings and nets, laid in the arena Keel tennis describes |

`programs/match_told.cap` tells a quarter in words. `programs/play_strip.cap` and `programs/strip.cap` draw a play or a move quickly. `programs/film.sh` films the play in the arena, or takes one moment of it.

## What the checks hold it to

- The ball never gains energy from a touch, and never passes through the ring, the arm or the post.
- Each rule is put to the umpire in both its ways, kept and broken.
- In a match nobody runs, leaps or throws beyond her own ability, no two bodies come closer than 400 mm from middle to middle, and passing, shooting and losing the ball come out near what elite matches show.
- In the play: planted feet stay put through the landing and the pivot, both hands stay on the ball, no elbow jumps, the defenders keep their 0.9 m, nobody touches anybody or the post, and the shot goes in through the ring.

## Limits

- A quarter has a few more goals than the British Superleague's: 34 to 36 for both sides together, against 25 to 32. Shots go in 80 to 85 times in a hundred, against 86 to 90, and the two sides together lose the ball 8 to 19 times, against 12 to 14. That is four quarters played from four different beginnings.
- The match is played by bodies that are round pillars with reaching arms. The people with skin, hands and feet play one worked-out play, not yet the match.
- Published release speeds for shots (3.1 to 3.7 m/s) are too slow to reach the ring from the height they were let go at. Here a ball leaves as fast as it must, 4.7 to 7.3 m/s.
- The hands push the ball at 3 to 7 m/s when it leaves; what is still missing to the ball's own speed would come from the wrist and fingers, which do not flick yet.
- They wear singlets and shorts: there is no skirt or netball dress in the wardrobe yet. The net on the ring hangs still as the ball goes through it.

What is published and what is supposed is in [SOURCES.md](SOURCES.md).
