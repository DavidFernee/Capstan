# Keel cricket

Cricket for Keel's athletes. So far it can do one ball from start to finish: a fast bowler runs in and bowls, a batter pushes forward and
leaves a gap between bat and pad, and the ball goes through it and into middle stump. The bails and the stump then do whatever the blow makes
them do. The players are invented.

- `lib/wicket.cap`: three stumps held up only by soil, two bails lying in grooves, and the ball. Nothing is told how to fall.
- `lib/delivery.cap`: how the ball must leave the hand to reach a chosen place, and its flight and bounce (from `research/keel-ball`).
- `lib/swing.cap`: swing and reverse swing, from how the seam is slanted, how fast the ball goes and how worn it is. The seam only keeps its
  slant if the ball is spun about the seam's own axis; spun any other way it tumbles and goes nearly straight. Drift and turn come from spin.
- `lib/batting.cap`: the stance, forward and back defensive, with where each hand and elbow goes and how firmly each hand holds. The hold itself is `holding/`'s, the one every sport here shares.
  `people_checks` measures every 20 ms that the bat goes through neither pads nor body, the arms not through each other, and no wrist past
  what a wrist can do. Where each elbow goes is chosen for the whole stroke at once, so that it never snaps from one place to another.
- `lib/bowling.cap`: the run-up and action, both players in their places, and how near the ball comes to everything it passes.
- `lib/over.cap`: one person bowling to another, ball after ball, each only as well as their own body and training allow. Nobody throws dice for a wicket: what comes of a ball is where it goes
  and what it meets. Trained men and beginners come out as different as they should.
- `lib/contact.cap`: bat on ball. The bat meets it as if flying free, so where it is hit decides how fast the ball leaves, whether the bat twists, and
  whether it is middled, comes off an edge or is missed. The two defensive strokes play a real ball and keep it down.
- `lib/laws.cap`: what each ball means: runs, extras, overs, who faces, who may bowl, ways of being out, who won, and leg before, for which the ball's own
  flight is carried on to the stumps as if no pad had been there.
- `lib/whites.cap`: the players dressed for a film: each made once and carried by their bones, their clothes worked out at every moment.
- `lib/drawn.cap`: the pitch, the wicket and the ball for the athletes' camera.
- `programs/on_ground.cap`: the same ball written out moment by moment for a real ground. `research/keel-sport/programs/moments.cap` stands it on any of the nine ovals and films it.

`check.sh` builds and measures all of it; `film.sh` draws the films. Where the figures come from, and which are assumed, is in `SOURCES.md`.

Not here yet: a bowler changing plan, runs (both strokes only defend), catches, the seam kicking off the pitch, attacking strokes, soft hands (a defended ball comes back at 14 m/s, too fast), fielding and keeping. Scoring leaves out retiring, five-run penalties, short runs, declaring and following on. In the film the ball's speed,
40 m/s, is set by hand; in an over it comes from the bowler. Grounds come from the stadiums' own work.
