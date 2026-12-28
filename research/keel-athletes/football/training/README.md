# Football training

Thirteen drills the players of `football/game` are put through, because faults show in a drill that a match hides. The players, the movement and the checks are the match's own.

```
Session d = drilled(11);  Game g = d.written();      // marking contests, ready for football/game/cast.cap
```

| | Drill | |
|---|---|---|
| 1 to 4 | 20 m sprint, Illinois run, 45 degree cuts, T-test | running, stopping and turning |
| 5, 6 | handball square, handball lanes | taking it and giving it on the move |
| 7, 10 | leading and kicking, goal kicking | |
| 8, 9 | ground balls, running bounces | |
| 11 to 13 | marking contests, tackling (front, side, behind), ruck work | two in contact |

The sources of each are in `drills.cap`. From `football/takes`:

- `timed 2` says how long everybody takes, how fast they go and what they do.
- `cast 900002 1000 180 96` looks a drill over with `lib/possible.cap`, as it does a match.
- `cast` with 0 for the last number writes everybody down, and `drawn` makes a strip of still pictures of that.

## What they found

Hands that went through the hip in a handball and through the knees at a ground ball; players sunk in the grass while they got up; anybody in the air falling at the wrong rate; feet that skated after a mark, and hopped in the middle of a crouch; a ball picked up at a run by legs that had stopped running. These are mended for matches as well, in `cast.cap`, `steps.cap` and `roam.cap`.

## Still wrong

- Marking contests: as the two part after the leap an arm goes up to 85 mm into the other player, one leaves the ground faster than legs could send her, and they come down faster than they could fall. That is where a recorded contest is fitted to players it was not recorded with.
- Tackling: a thigh or a hand up to 60 mm inside the other player as they come apart, and one foot that slides 50 mm.
- Handball square, leading, ground balls, goal kicking and rucks: one to three moments each when somebody falls faster than they could, or stops a little harder than boots hold on grass.
