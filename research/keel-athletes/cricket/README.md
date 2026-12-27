# Keel cricket

Cricket for Keel's athletes. So far it can do one ball from start to finish: a fast bowler runs in and bowls, a batter pushes forward and
leaves a gap between bat and pad, and the ball goes through it and into middle stump. The bails and the stump then do whatever the blow makes
them do. It can also play on: batters who mean to score drive and pull, the ball runs over the outfield, eleven fielders go after it, and the batters
run what they can. The players are invented.

- `lib/wicket.cap`: three stumps held up only by soil, two bails lying in grooves, and the ball. Nothing is told how to fall.
- `lib/delivery.cap`: how the ball must leave the hand to reach a chosen place, and its flight and bounce (from `research/keel-ball`).
- `lib/swing.cap`: swing and reverse swing, from how the seam is slanted, how fast the ball goes and how worn it is. The seam only keeps its
  slant if the ball is spun about the seam's own axis; spun any other way it tumbles and goes nearly straight. Drift and turn come from spin.
  It is also what the seam does off the pitch: the seam stands proud, so a ball that lands with it leaning is pushed over. A seam that nods in the air may lean either way as it lands, and nobody can say which.
- `lib/batting.cap`: the stance, forward and back defensive, a drive off the front foot and a pull off the back foot, with where each hand and elbow goes and how firmly each hand holds. The hold itself is `holding/`'s, the one every sport here shares.
  `people_checks` measures, the bat every 5 ms and the arms every 20, that the bat goes through neither pads nor body, the arms not through each other, and no wrist past
  what a wrist can do. A batter gets down to a lower ball with the knees, not the hands. The bat's path in the drive and the pull was found by
  `programs/settle_bat.cap`, which looks for one the arms can make. Where each elbow goes is chosen for the whole stroke at once, so that it never snaps from one place to another.
- `lib/bowling.cap`: the run-up and action (keel-athletes' own, held to measurements of elite men), both players in their places, and how near the ball comes to everything it passes.
- `lib/over.cap`: one person bowling to another, ball after ball, each only as well as their own body and training allow. Nobody throws dice for a wicket: what comes of a ball is where it goes
  and what it meets. Trained men and beginners come out as different as they should.
- `lib/contact.cap`: bat on ball. The bat meets it as if flying free, so where it is hit decides how fast the ball leaves, whether the bat twists, and
  whether it is middled, comes off an edge or is missed. The two defensive strokes play a real ball and keep it down.
- `lib/outfield.cap`: the ball let go on after the bat: through the air, off the grass, and rolling until it stops.
- `lib/field.cap`: eleven fielders in their usual places. Whoever can get to the ball first does, at their own running speed; a catch is held only if the
  hands close at the right moment in the right place; the throw goes to the nearer end, as fast as that arm can send it, once
  they have changed the way they are going and come round: a step or more, by how fast and which way they were running. The batters guess how long they have, and can guess wrong.
- `lib/plan.cap`: what the bowler means to bowl. Five kinds of ball, each thought better or worse of by what has come of it, and mostly started afresh for a new batter.
- `lib/game.cap`: two invented sides playing on, one ball at a time; ball number n is always the same ball, unless the bowler is left to plan.
- `lib/fielding.cap`: what a fielder looks like: down and ready, up and running, and the ball scooped up between both hands on the move. Any run of more than a few steps is worked out footfall by footfall with the athletes' shared running (`lib/gait.cap`): off from a stand, or out of the bowler's follow-through, up to that person's own speed, and to a stop past the ball. Then they push off the outside foot, come round to the stumps in as many steps as it takes, and throw overarm with the athletes' shared throw (`lib/sports.cap`), which is held to measurements. The ball is carried in both hands, then in the fingers of the right, and leaves them at the ball's own speed, within 40 ms of when `field.cap` says. A planted foot moves 3.3 mm in a hundredth of a second at most.
- `lib/receiving.cap`: somebody at the stumps for a throw. `lib/field.cap` sends whoever can be there soonest (the keeper, the bowler or a slip), round the wicket and never through it.
  They run in, brake, turn to the throw, take it in both hands a stride behind the stumps, wherever it comes, and sweep the ball through the bails; from the touch on, the
  bails are `lib/wicket.cap`'s to work out. A throw goes over the bails to them. When nobody can be there in time, a fielder near enough throws at the stumps instead.
- `lib/catching.cap`: somebody under a ball in the air: a few steps in, sideways or back, or, if it is further, turned and running with the eyes on it, by the
  athletes' shared footwork (`lib/footwork.cap`, `lib/bearing.cap`). They stop in time if they can, get the hands to it early, and draw them in with it: at the chest, over the
  head, down by the shins, over a shoulder or in one hand at full stretch. The arms go round the legs and trunk, never through them. A dropped ball falls off the hands.
- `lib/running.cap`: the batters between the wickets: out of the stroke, the bat in the right hand, down at the far crease to ground it, and round again for another. The run is the athletes' shared one (`lib/footwork.cap`), from the feet the stroke left: a planted foot moves 5 mm in a hundredth of a second at most. Turning for a second they stop within about a tenth of what the ground gives, 11 m/s².
- `lib/striding.cap`: how a run begins from wherever a stroke has left the feet.
- `lib/cricketer.cap`: cricketers' own builds, from the shared `built_for(IN_CRICKET, ...)`: bowlers taller than batters, both then trained for what they do.
- `lib/keeping.cap`: the keeper: down as the ball is bowled, up as it pitches, a step across, both gloves round it and drawn back with it. A ball they cannot reach runs on for byes.
- `lib/laws.cap`: what each ball means: runs, extras, overs, who faces, who may bowl, ways of being out, who won, and leg before, for which the ball's own
  flight is carried on to the stumps as if no pad had been there.
- `lib/whites.cap`: the players dressed for a film: each made once and carried by their bones, their clothes worked out at every moment.
- `lib/drawn.cap`: the pitch, the wicket and the ball for the athletes' camera.
- `programs/on_ground.cap`: the same ball written out moment by moment for a real ground. `research/keel-sport/programs/moments.cap` stands it on any of the nine ovals and films it.
- `programs/game_ground.cap` and `programs/dressed.cap`: any ball of `lib/game`'s match written out the same way, with whoever is wanted in it. The first works the ball out and moves the players; the second dresses them. `lib/told.cap` is the numbers that go from one to the other. The game and the people together are more than the compiler takes in one program.

`check.sh` builds and measures all of it; `film.sh` draws the films. Where the figures come from, and which are assumed, is in `SOURCES.md`.

A batter defends with soft hands: the bat gets there early and is already drawing back, so a fast ball drops at about 5 m/s off the front foot and 8 off the back.

A batter goes to where the ball was going as it landed, and has no time to follow what the seam then does, so a ball that seams finds the edge far oftener than one that does not.
Left to it for 320 overs, with a bowler who plans, these batters score at about four an over and lose a wicket for every 26 runs or so, still far more often than in Tests.

Batters who mean to score sometimes drive over the top, nearly as hard as they can, and nobody times a ball perfectly: that is what puts balls in the air to be caught.
Out leg before is still commoner beside being caught than in Tests, and being bowled rarer: SOURCES.md has the count.

`programs/able_checks.cap` watches every movement here with the athletes' `lib/possible`, and finds 53 things no body can do (216 before the training below). `programs/training_checks.cap` puts six men and women of different builds through seven drills: shadow batting, nets, bowling at targets, keeping, catching, fielding and throwing, and running between the wickets. It counts the goes with something no body can do, and may not count more than last time. The strokes were worked out again by a search over the trunk, hips, hands and bat, with the feet held; `lib/turning` takes somebody from one way of standing to another by turning and stepping, and `put_right_from` there puts a whole run or throw right with `lib/doable`.

Not here yet: a catch dived for, a taker who moves for a throw that comes wide, throws after a dropped catch or of less than 4 m, left-handed throwers, a second bowler with other habits, a captain who moves the field, a keeper who dives or stands up to the stumps, and other strokes than these five and a push for one. Nothing but the far stumps and the fielders who go for it is in the ball's way.
A batter's best bat speed comes from `training/`, and is about a third above what has been measured in good hitters, so these strokes are played at 65 parts in a hundred of the most they can do.
Scoring leaves out retiring, five-run penalties, short runs, declaring and following on. In the clean-bowled film the ball's speed, 40 m/s, is set by hand; everywhere else it comes from the bowler.
Grounds come from the stadiums' own work.

`clear_checks` puts everybody in each ball, their bats and the stumps into `keel-physics`' `lib/apart`, moment by moment (`lib/clear`), and says who had to be moved out of whom, and how far.
