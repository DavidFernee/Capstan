# Keel basketball

Basketball in Capstan: a court, a ball and two baskets that behave, the rules, twenty people who can do only what their training lets them, a match that comes out of it, and nine of Australia's arenas to play it in. No C compiler, no other language, no recorded motion.

It is played to FIBA's rules of 2026. Both sides are invented; nobody here is a real player, and no club, competition or sponsor is shown. The arenas are real places, drawn from what is published about them, and are likenesses, not surveys.

```
research/keel-athletes/basketball/check.sh        # after `make native`: builds everything and runs every check
```

| File | What it holds |
|---|---|
| `lib/court.cap` | the court, its lines, the sizes of ring and board, and the five positions |
| `lib/hoop.cap` | the ball on the ring, the glass and the net, and how a shot is aimed |
| `lib/laws.cap` | a referee: the clocks, dribbling, travelling, three, five and eight seconds, goaltending, fouls and free throws |
| `lib/squad.cap` | the players: heights by position, bodies and abilities from their weeks of training |
| `lib/match.cap` | a match between two fives, every pass and shot thrown through the air and at the ring |
| `lib/moves.cap` | what a body does: dribbles standing and running, a pass, a catch, a jump shot, a layup, a slide, a hand up at a shot, a rebound |
| `lib/low.cap` | going along low: a defender's slide and a run out at a shooter; and hips that come down no faster than they would fall (`falls_no_faster`, held to by `drill_checks`) |
| `lib/holds.cap` | hands put to a basketball: one, both, and the passes |
| `lib/drills.cap` | the training: thirteen drills, each worked out whole |
| `lib/play.cap` | a play worked out whole: four men, one ball, a pass to the wing and a three over a defender running out |
| `lib/team.cap` | the same men as they are drawn |
| `venues/arenas.cap` | the court laid in nine arenas |
| `venues/outsides.cap` | what each of them looks like from outside |
| `venues/surroundings.cap` | the kind of place each stands in: streets, bush, beach, river, hills, trees and cars |
| `lib/dribble.cap` | the ball kept bouncing: how high, how far ahead, which hand, for the drills and the match |
| `lib/throws.cap` | what netball's shared bodies ask of a sport, answered for basketball: dribbling between two holds, low stances, how each pass and shot is thrown |
| `lib/taped.cap` | a play of the match written down as it is played, for the bodies to be moved by |

The people are keel-athletes' own: bodies, faces, hair, hands, clothes, running, shuffling and the jump shot all come from the shared files, so what is improved there is improved here. Only what is basketball's alone is in this folder.

`programs/match_told.cap` tells a match in words, and `programs/match_sums.cap` adds it up. `programs/strip.cap` and `programs/play_strip.cap` draw a move or the play quickly, and `programs/drill_strip.cap` a drill. `programs/possible_plays.cap` looks through a play of the match for what no body can do, `programs/match_strip.cap` draws nine moments of it quickly, and `programs/match_acting.cap` writes any of the ten down for `programs/figure.cap` to draw whole. `programs/player_photo.cap` takes one man's picture, from the play (`programs/acting.cap`) or from a drill (`programs/drill_acting.cap`), and `programs/figure.cap` writes the four out for `programs/arena_photo.cap` to stand on an arena's floor.

## The arenas

John Cain Arena and Rod Laver Arena (Melbourne), the Sydney SuperDome, Perth Arena, Brisbane Entertainment Centre, Adelaide Entertainment Centre, Cairns Convention Centre, Wollongong Entertainment Centre and the Derwent Entertainment Centre (Hobart). They are called by their own names, not by whoever pays for the sign.

## The training

Dribbling with the right hand and with the left, crossing over, dribbling through cones, defensive slides, sprints to the lines and back, lay-ups from the right and from the left, passing in pairs (from the chest, off the floor and from over the head), closing out, boxing out for a rebound, a three man weave, and form shooting from the free-throw line. Watching a movement by itself showed what the play had hidden:

- In the jump shot the ball stood nearly still over the forehead and jumped off the hand; now the arm drives it all the way, and it leaves at the speed it had. Passes and lay-ups do the same, and a catch gives with the ball.
- A defender slid nearly upright with straight legs; now the hips are down, the hand is in the lane and the feet do not cross.
- A runner turned round at a line on the spot; now he stops himself over a planted foot, side on, and goes back low.
- A ball crossed from hand to hand went through the front leg, and nobody could dribble or lay it up with the left hand at all.
- Somebody passing took a step at every pass and never went back, and the chest jerked a little at each step of a run.

## What the checks hold it to

- The ball never gains energy from a touch, and never passes through the ring or the glass.
- Each rule is put to the referee both kept and broken.
- In a match nobody runs, leaps or throws beyond his own ability, and points, shooting and lost balls come out near the NBL's averages.
- In the moves: the hand is on the ball for as long, and at the heights, that were measured for a dribble; both hands reach it; no elbow or wrist bends further than one does; the ball leaves the shooter within three hundredths of the height measured.
- In every drill: the watch finds nothing a body cannot do, the limits every Keel body is held to as it is drawn (`lib/limits.cap`) change nothing that shows, there or in the play, each hand that has the ball is on it, the ball leaves a hand within 3 m/s of what the push made of it (0.5 in the shot), left-handed drills use the left hand only, and shots go in.
- In four plays of the match, all ten bodies: no more things a body cannot do than are known and written below under limits.
- In the play: planted feet stay put, hands stay on the ball, no elbow jumps, nobody touches anybody, the watch that every sport shares (`lib/possible.cap`) finds nothing a body cannot do, both feet are behind the arc, and the shot goes in.
- In every arena: each row sees over the head in front, the seats come within six in a hundred of the number published, and the lines drawn are the lines the referee judges by.

## Limits

- Set beside the NBL's averages over six matches (`match_sums`), the sides score 95 in forty minutes, as the league does, and lose the ball 12 times, as it does. They take too few offensive rebounds (26 in a hundred against 32), make a few too many threes (40 in a hundred against 35) and slightly too few twos (53 against 56), and pass a little too much before a basket (23 assists against 21).
- The match's ten players are real bodies on their feet, but not faultless. Over 130 seconds of twelve plays the watch still finds about one small thing a second among all ten: an arm a few centimetres in somebody else's in a crowd, hips that do not quite fall as they would as somebody lands, a thigh turned a little far in a leap. At a lay-up or in a hurried catch a hand can be up to 35 cm from the ball it is meant to have. `check.sh` holds four plays to no more than they have now.
- A ball that goes out is put back in the hands of whoever throws it in; nobody is seen to fetch it.
- Only men are drawn so far, though the squad and the match take women too.
- The dribble is measured for somebody standing. Its heights at a run, the layup, the hand up at a shot and the rebound are shaped by eye, and so is how each drill is run: the cones' spacing, the paces and how low anybody goes. A lay-up from the left is the one from the right, mirrored.
- The net hangs still as the ball goes through it, and no picture is a film.
- Of the arenas, only seat numbers, places and a few sizes are published. Rows, heights and most measurements are ours. Seats, walls and outsides are shaped by eye from photographs. What stands round each arena is the right kind of place and no map: a hill, a beach or a railway is there, but only roughly where it really is, and no house or tower is a real one. Nobody walks in the streets yet, and from outside the arenas are only drawn by day.

What is published and what is supposed is in [SOURCES.md](SOURCES.md).
