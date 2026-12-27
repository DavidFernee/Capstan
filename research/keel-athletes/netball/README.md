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
| `lib/laws.cap` | what the umpires know: footwork, three seconds, offside, obstruction, contact, over a third, out, centre passes, and what is given for each |
| `lib/squad.cap` | the players: heights by position, bodies and abilities from their weeks of training |
| `lib/match.cap` | a match between two sevens, every pass and shot thrown through the air and the ring |
| `lib/moves.cap` | what a body does: four passes, a leaping catch with a landing and a pivot, a shot, and arms over a shot |
| `lib/play.cap` | a feed into the circle, worked out whole: four women, one ball, a defended shot |
| `lib/team.cap` | the same women as they are drawn, with their positions front and back |
| `lib/cast.cap` | the four women of the single play, drawn at a moment or carried through it |
| `lib/tape.cap` | a stretch of a match kept moment by moment, 40 ms apart, with what players do while the ball is dead, and room between them |
| `lib/bodies.cap` | everybody in that stretch as real bodies: football's planted feet, turning about the landed foot, reaching, catching, throwing, shooting, arms over a throw |
| `lib/giving_way.cap` | the fourteen together: arms go round other people, the post and the ball, and nobody is past what a body can do (`../lib/limits.cap`) |
| `lib/at_ease.cap` | whoever waits sways and shifts her weight from leg to leg, by the shared rules of standing (`../lib/afoot.cap`) |
| `lib/umpires.cap` | the two umpires, who go up and down the side lines and round behind the goals with the play, whistle, and signal what they gave |
| `lib/drills.cap` | twenty-one drills any netball side trains with, thrown and caught by the same players: passes in pairs, corner spry, lead, land and pivot, cross ball, box, arms over the pass, shoot and rebound, weave, dodge and drive, shadowing, intercept, shooting round the circle, centre pass play, figure of eight, star run, cut the cake, shuttle |
| `lib/moving.cap` | those bodies as bones and turns, for a browser (`web/pack.py` packs them to 95 bytes a moment); and the ball, with its spin, every 10 ms |
| `web/` | a page that plays the drills and a match: arena, cameras, score |
| `venues/arena.cap` | a netball floor, posts, rings and nets, laid in the arena Keel tennis describes |

`programs/whistle.cap` makes the umpires' whistle from the air blown through it (`research/keel-physics/lib/whistle.cap`). `programs/match_told.cap` tells a quarter in words. `programs/drilled.cap` writes a drill out for the page, and `programs/possible_drills.cap` says what in a drill or a stretch of match no body could do, by the training library's `lib/possible.cap`. `programs/play_strip.cap` and `programs/strip.cap` draw a play or a move quickly. `programs/film.sh` films the play in the arena, or takes one moment of it.

## The page

`web/make.sh OUT` makes everything the page needs: the fourteen players and two umpires from the shared Keel people as they are at that moment (bodies, faces, hair, hands), and the match. `people`, `moves` or `drills` after OUT makes only that. Run it again after the shared bodies improve and the page has the improvement; nothing of a body is kept here. What it makes, about 90 MB, is not in the repository. `web/crowd.py` makes the crowd's pictures.

Capstan works out the match, the ball, the people and every movement. The page itself (`web/index.html`, `arena.js`, `figures.js`, `net.js`, `page.js`: WebGL 2 and no library) draws them, and works out two things of its own, how the cords of the two nets hang, stretch and swing as the ball goes through, and the sound of the ball on the floor and in hands, from how stiff a blown up ball is: it carries each body by its 64 bones, with two shadows, a glossy floor, a ball that squashes where it meets the floor, and cloth panels and letters drawn sharp at any distance. It keeps two of each player, one for near and one for far, and draws less when a computer is slow.

## The ball

Every flight begins with how fast, how high and with what spin it left a hand, and then only gravity, the air, the floor, the ring and the net, or another hand, change it. The passer picks the throw: a flat push from the chest, one from the shoulder, one over the top or a bounce, each at a pace that suits how far off and how closely marked the catcher is.

It is the same ball all quarter. When it goes out it rolls on or comes off the wall until somebody fetches it, and she throws it in from where it crossed the line. After a goal it falls through the net and bounces; whoever is nearest picks it up, and throws it back to the centre, carries it, or gives it to somebody who does.

## What the checks hold it to

- The ball never gains energy from a touch, and never passes through the ring, the arm or the post.
- Each rule is put to the umpire in both its ways, kept and broken.
- In a match nobody runs, leaps or throws beyond her own ability, no two bodies come closer than 400 mm from middle to middle, and passing, shooting and losing the ball come out near what elite matches show.
- In the play: planted feet stay put through the landing and the pivot, both hands stay on the ball, no elbow jumps, the defenders keep their 0.9 m, nobody touches anybody or the post, and the shot goes in through the ring.
- In a minute of a match (`acted_checks`): a foot that is down stays down where it is, both hands are on the ball while she has it, the ball never jumps, bends only where something touches it, is never drawn into a hand faster than it came and is never inside whoever has it, no arm goes into a trunk, nobody's hips drop faster than out of a leap, nobody runs in a crouch, nobody goes through anybody, and defenders keep off whoever has the ball.

## Limits

- `possible_drills` counts what `lib/possible.cap` says no body can do. In the twenty-one drills together it finds 2: a shoulder one degree past its stop, and a hand 27 mm into a head. In 35 seconds of a match among sixteen people it finds 24: arms in one another where two go for one ball, two feet 41 and 56 mm in somebody else's, starts and stops up to an eighth harder than the floor allows, a forearm in her own head or chest, and one fall that is too quick.
- A quarter has about 30 goals for both sides together, against 25 to 32 in the British Superleague, and shots go in about 83 times in a hundred, against 86 to 90. The two sides together lose the ball about 24 times a quarter, against 12 to 14: still too often. That is 48 quarters from different beginnings: 23 to 37 goals, 29 on average.
- The match is decided by round pillars with reaching arms; the bodies follow it afterwards. So a hand sometimes meets the ball a little aside of where the pillar caught it, legs that run side by side can brush, and an elbow can swing faster than it should for a moment as a catch begins. `acted_checks` counts all of these.
- In the page muscles do not bulge and flesh does not sway, though the shared bodies now can: the page moves skin by bones only. Faces do not change and nobody blinks. The crowd are flat pictures. The sounds are the umpires' whistle and the ball; nobody has compared either with real ones by ear. Shoes are silent.
- Published release speeds for shots (3.1 to 3.7 m/s) are too slow to reach the ring from the height they were let go at. Here a ball leaves as fast as it must, 4.7 to 7.3 m/s.
- The hands push the ball at 3 to 7 m/s when it leaves; what is still missing to the ball's own speed would come from the wrist and fingers, which do not flick yet.
- They wear singlets and shorts: there is no skirt or netball dress in the wardrobe yet. In the arena pictures the net on the ring hangs still as the ball goes through it; in the page it bulges, is carried along and swings.

What is published and what is supposed is in [SOURCES.md](SOURCES.md).
