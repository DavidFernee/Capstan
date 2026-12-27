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

- Tackling: hands inside the player's own thighs, and a wrist bent too far, as she gets up. From her back she is up too soon: she sits, stands and bends again within half a second, which is in the recorded take.
- Marking contests and rucks: thighs too far back in the leap, and a push off the ground harder than legs give.
- Handball square: some stops harder than boots hold on grass.
- Goal kicking: the kicking thigh goes further back than a hip lets it.
