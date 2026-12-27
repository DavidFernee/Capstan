# Keel Football

The moves of Australian rules football, women's game first, for Keel's athletes. Every player drawn is invented.

```
Footy f = footy(FOOTY_DROP_PUNT);      Played g = footy_played(b, f);     // a move, worked out for one body
Stance p = footy_at(b, f, g, ms);      BallAt o = footy_ball(b, f, g, ms); // her, and the ball, at a moment
```

- `moves/form.cap` is how a move is put together: limbs by angles, hands bent to where the ball is, and the ball in flight.
- `moves/play.cap`, `moves/kicks.cap`, `moves/against.cap` and `moves/signals.cap` are the moves; `moves/footy.cap` names them. [MOVES.md](MOVES.md) lists every one the game needs and which are done.
- [SOURCES.md](SOURCES.md) gives the published figures the moves are held to, and says where only men's figures were found.
- `moves/bodies.cap`, `moves/tackle.cap`, `moves/bump.cap`, `moves/ruck.cap` and `moves/pack.cap` are two players in contact; `moves/held.cap` is the breath they brace on, and `moves/taken.cap` reads one worked out before.
- `programs/strip.cap` draws a move as a strip of small figures, and `programs/pair.cap` a tackle, bump, ruck or marking contest; `programs/film.cap` films a contest on the lifelike players: some minutes to make them, then about a minute a frame. `programs/drill.cap` runs every contest over by itself, as at training, and looks for what no body can do. `check.sh` builds and measures all of them.

Use `footy_at` and not `g.at` wherever the ball is seen: it puts the palms on the ball for that body. `f.sets_out` and `f.ends` say how a move begins and
ends (`FROM_RUN` is the right foot landing, the first beat of a run). `ball_leaves(f, speed)` gives the ball's velocity for the speed of the foot or fist that struck it.

The moves are technique only. There is no luck, skill or tiredness in them.

## Tackles, bumps, rucks and marking contests

Two players in contact are not a drawn move. Each is fifteen parts with a woman's weights, moved only by muscles of limited strength, with grips that can slip.
`tackled(kind, carrier, tackler)` and `ruck(kind, a, b, first_wins)` and `bumped(a, b)` and `pack(kind, a, b)` work one out in `keel-physics`, and `takes/` holds fifteen worked out already:

```
if (let p = pair_read(text)) { p.a.at(b, ms);  p.b.at(b, ms);  p.ball_at(ms); }      // p.met_at, p.hit_at in ms; p.first and p.second are the two players
```

Use the takes with the photographic people: those and the physics together are more than the compiler takes in one program. `check.sh keep` works them out afresh.

- Nobody is a dropped doll (`moves/alive.cap`). Each sees the other or the ball coming and turns her head to it, braces, folds up as she falls, lets go, gets up, and steps clear. The one on top gets up by way of hands and knees and one knee. The one on her back sits up with a hand on the grass beside her, brings the leg on that side round behind her on to its knee, and stands from there. A tackle takes about five seconds and ends with both standing.
  Getting up from her back takes 2.35 seconds. Young adults took [2.6 and 3.7 seconds on average](https://pmc.ncbi.nlm.nih.gov/articles/PMC7460168) in two studies, from lying flat; she is half sat up already when she starts. They got up in many ways, so the way she does it is our choice. How far she turns is judged by eye.
- They run into every tackle and bump as `lib/gait.cap` has people run, which was fitted to measurements. In what moment of her stride one meets the other is chosen, and it matters: a player caught between steps goes further.
- She gets up with the ball drawn in under the arm that is nearer it, and steps up with the other foot, so that her knee does not come up into it.
- The front tackle checks the runner at 2.0 to 2.3 kN across three pairs (alike, small on tall, tall on small), where men in a rugby shoulder tackle measure 2.9 ± 0.7. From the side it is 2.2 to 3.0 and from behind 2.7 to 3.2. A tall tackler bends her knees and not her back, or her head would arrive first. How hard a tackle is turns on where in her stride each of them is, so the last strides of each kind (`steps`, `aside` in `moves/tackle.cap`) were chosen by trying, and have to be chosen again whenever the running changes. No figures for women were found.
- Backs, hips, ankles and shoulders stop where real ones do (`moves/bodies.cap`), and what is still past a stop when a contest is kept is put right (`moves/mends.cap`). The first drill found 158 joints past their range or limbs in the same body, which no match had shown; 11 are left.
- The physics pushes a player about by the hips, and her feet used to slide along under them. `moves/stepped.cap` gives her real steps instead: a foot stays where it was put until the body is 110 mm past it, one at a time, and the toes bend as the heel comes up. `made_whole(bout)` does this and the mending. Feet slid 27 m in all over the fifteen contests; 4 m is left, mostly where somebody is being dragged. The lengths and times of a step are chosen by eye.
- As kept, two players in contact go up to about 100 mm into each other by the straight rods `lib/possible.cap` measures with, most of all in the tackle from behind. `match/apart.cap` parts them as they are drawn: in the ruck leap the skins are 65 mm into each other without it and 18 mm with it, where 30 is allowed. A hand or foot caught between two others could dart from one side of them to the other; it now takes the way that leaves least amiss and darts least.
- Whoever sees a tackle coming breathes in and holds it hard through the hit (`moves/held.cap`), which makes her trunk stiffer by a measured amount, and lets it go after. One who is caught from behind has her breath knocked out, which is assumed. It hardly changes how hard the hit is: about 0.1 kN. `moves/breaths.cap` gives the breath of each player in a take, for showing it on a lifelike one.
- The tackler slows as she nears, shuffles sideways into line and drives in (`lib/footwork.cap`), so front and side tackles meet about a second in.
- The ball in a tackle has its own weight and stays only as long as her hands can hold it. `tackled_with(kind, a, b, GRASP_LOOSE)` spills it; `tackled_out(kind, a, b)` gets a handball away, from the front or the side. From behind her arms are pinned and she cannot.
  A handball's speed and heading are given, not made by the fist. How hard hands hold a ball is assumed.
- Who wins the tap in a ruck is given, not fought for.
- Nothing goes through anything: `check.sh` holds that no two parts are left in each other and that the ball is in nobody. A tap goes to the nearest side with room for it.
  Hips stop where a hip's ligament stops them, and the ground's push goes up through her middle, so she lands on her feet. Knees, elbows and necks have no such stop yet.
- Hands and heads are drawn a little differently from the solid parts that touch, so fingers can still overlap another player by a finger's breadth or so.
- A bump carries on for both at a run: the one who is hit goes off her line, a small player further than a tall one. She reaches for the ground with whichever leg is free and keeps her feet. The knock is 0.7 to 1.9 kN; how hard bumps are between women was not found.
- A contested mark is taken from three steps of a run-up and a leap off one foot, and both run on after they land. The ball is met about 1.5 s into the take: read `hit_at`, and do not assume it.
- A hand turns no faster than 24 degrees from one kept pose to the next (assumed, about a throw's forearm roll). Without that a hand put to the grass turned over between two rows of a take, and the pose between them went through the ground.
- A tackler taller than the one she tackles drops her hips by the difference in their heights. Otherwise her arms are at the other's head, which the rules forbid. Getting up again she draws her arms in first and puts her hands down beside the other's head.
- In a marking contest the ball is a thing with weight, kicked in, and whoever reaches it first has it: hands that close on it mark it, a fist knocks it on. `pack(MARK_HELD, a, b)` has the spoiler set out late and `MARK_SPOILED` in time, but a short spoiler in time behind a tall marker still misses out.
  Both keep to the leap they have made until 580 ms, when they are coming down; only then do their weight and the knocks move them. How far a fist sends the ball is given, and how far apart they jump is chosen.

## Limits

Joints are checked by eye and by the figures in `check.sh`, not against filmed players. The ball is carried by the hands and not held by friction here;
that physics is in `research/keel-ball`.
