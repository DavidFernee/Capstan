# Keel Football

The moves of Australian rules football, women's game first, for Keel's athletes. Every player drawn is invented.

```
Footy f = footy(FOOTY_DROP_PUNT);      Played g = footy_played(b, f);     // a move, worked out for one body
Stance p = footy_at(b, f, g, ms);      BallAt o = footy_ball(b, f, g, ms); // her, and the ball, at a moment
```

- `moves/form.cap` is how a move is put together: limbs by angles, hands bent to where the ball is, and the ball in flight.
- `moves/play.cap` and `moves/kicks.cap` are the moves; `moves/footy.cap` names them. [MOVES.md](MOVES.md) lists every one the game needs and which are done.
- [SOURCES.md](SOURCES.md) gives the published figures the moves are held to, and says where only men's figures were found.
- `programs/strip.cap` draws a move as a strip of small figures; `check.sh` builds and measures all of them.

Use `footy_at` and not `g.at` wherever the ball is seen: it puts the palms on the ball for that body. `f.sets_out` and `f.ends` say how a move begins and
ends (`FROM_RUN` is the right foot landing, the first beat of a run). `ball_leaves(f, speed)` gives the ball's velocity for the speed of the foot or fist that struck it.

The moves are technique only. There is no luck, skill or tiredness in them.

Limits: joints are checked by eye and by the figures in `check.sh`, not against filmed players. The ball is carried by the hands and not held by friction here;
that physics is in `research/keel-ball`.
