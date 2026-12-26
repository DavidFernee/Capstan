# Keel soccer: the players

![A shot and a keeper's dive at Hindmarsh, in Keel](images/save.jpg)

What a soccer player does with the ball that no other sport here does, and two invented sides to do it. The grounds, the pitch and the ball in flight are in [keel-sport](../../keel-sport/README.md#soccer).

    Soccer f=soccer(INSIDE_PASS);   Played g=played(b,f.m);   Stance p=g.at(b,ms);   Round o=soccer_at(b,f,g,ms);
    Athlete a=soccer_player(p,QUANDONGS,0);   Placed_ t=set_moving(a,KEEPER_DIVE,700,true);

**Everyone is made by Keel's shared body classes**: bodies, faces, hair, hands and clothes from `lib/`, keel-hair and keel-hands, running and kicking from `lib/gait`. This folder adds only the moves and the kits, so whatever is made better there is better here.

## The moves

| Move | Held to | What was found |
| --- | --- | --- |
| Side-foot pass | Measured | Foot 12.2 m/s at the ball (13.5 measured), knee opening at 1,000 degrees a second (1,023), leg turning out at 775 (659), ball at 1.43 times the foot's speed (1.32) |
| Throw-in | Measured, one player | Leaves at 16.7 m/s (16.3 to 18.2), but the drawn hands bring the ball to only about 13.8 m/s; trunk, upper arm and forearm each quicker than the one before |
| Keeper's dive | Partly measured | Knees 55 degrees and feet 80 hundredths of a leg apart to begin with (55 to 58 and 75); 0.84 s from moving to the ball (0.97 to 1.05); 1.23 m/s when the far leg has pushed (0.96 to 1.43). The flight is physics; the push of the near leg and the slide are supposed |
| Taking a ball down | By eye | Nothing measured was found |
| Running with the ball | By eye | The run is `lib/gait`'s, held to its own papers; the touches are supposed, and the ball rolls between them as keel-sport's does |
| Standing block tackle | By eye | Nothing measured was found. Nobody is on the other side of the ball yet |
| Shot, header | Measured elsewhere | `lib/sports`'s own: see [training/MOVES.md](../training/MOVES.md) |

`check.sh` builds everything and runs 64 checks: the figures above, planted feet that stay put, nothing under the ground, no limb that jumps, and a ball that goes no faster than it should. `programs/strip` draws a move as a row of small figures.

## Limits

- **A move plays at the speed it was written, whoever does it.** What training makes somebody able to do (`training/doing`) is not asked yet.
- Moves are written right-footed, and a dive to the keeper's left. `moment_of(b,which,ms,true)`, or 50 more than a move's number, gives the other side.
- Keepers have no gloves.
- Nobody plays a match: these are single moves. There is no defender, no wall and no offside.
- Sizes, faces and numbers are made up. No club's, league's or maker's mark is here, and nobody is real.

## Papers

- Nunome and others, ISBS 2020: side-foot kicks at three levels of effort, eight university players.
- Shinkai and others, ISBS 2008: how long foot and ball touch.
- Kellis and Katis 2007, PMC3786235: a review of soccer kicks.
- Brown and others, ISBS: the long throw-in; Linthorne and Everett 2006: at what angle to let go.
- PMC7739625 and PMC7739716: how ten elite keepers dive, and what each leg does. Only their summaries and tables were used.
