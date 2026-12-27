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

`check.sh` builds everything and runs 64 checks on the moves: the figures above, planted feet that stay put, nothing under the ground, no limb that jumps, and a ball that goes no faster than it should. `programs/strip` draws a move as a row of small figures.

## A game to play

`web/` is a page on which two sides of eleven play at Hindmarsh, two, four or ten minutes a half, with a person steering one side, or watching; and where the players are sent round fifteen training drills, timed or counted, at full speed or slowly. The whole game is Capstan, compiled to WebAssembly; `web/page.js` passes on what is pressed and draws what it is told.

| Part | What it does |
| --- | --- |
| `game/ball.cap` | The ball, to the thousandth of a millimetre what keel-sport's `lib/soccer.cap` does, and the posts, bar and net |
| `game/nets.cap` | Two nets of 585 knots, that hang, and give when a ball goes in |
| `game/play.cap`, `game/minds.cap` | The rules that are kept, and what each player decides. Fouls, throw-ins, corners, goal kicks, free kicks, penalties; offside; no cards or added time. A ball that goes out is fetched, or a spare is taken |
| `game/referee.cap` | The referee: one more body, moved and tired as the players are, who keeps to a diagonal 9 to 12 m from the ball, points for a throw-in, corner, goal kick or goal, and blows for a kick-off, foul, offside, penalty and the end of a half. The sound is `football/game/whistles` from physics, heard 55 m off. `programs/referee_checks` holds it over a whole match. |
| `game/acting.cap` | Everybody's bones, fifty times a second, from `strides.cap`: feet that stay where they are planted, hips turned toward the run, eyes on the ball. At a walk and a jog each of them has strides of their own, made by their own muscles (`lib/walked.cap`); from 3.5 m/s it is the measured averages of `lib/footwork.cap`, because the muscles still fold a runner's knee 10 to 20 degrees less than measured runners do. Whoever waits sways, shifts their weight, looks about and now and then moves a foot, by the shared rules of `lib/afoot.cap`: six ways of it, sixteen seconds each |
| `game/drills.cap` | There and back, the T-test, the Illinois run from face down, a box, a weave, a passing square, shooting and jockeying; then the rest of a training session: first touch, passing in pairs and in a triangle, crossing, heading, defending one on one and goalkeeping, round witches hats |
| `web/make.sh OUT` | Makes the page from the shared bodies as they are now |

Nobody runs faster than her own best (`game/abilities.cap`, from `squad.cap`), and tired legs run slower. What she has just done sets how hard she breathes: the chest and belly rise and fall, and when she stops spent she puts her hands on her knees. Every pose in `strides.cap` goes through [`lib/doable`](../lib/doable.cap), so none asks more than a joint can do. How a player thinks, how a net gives and how somebody falls are supposed, and set by eye.

### What the drills showed

| Drill | Here | Measured in amateur women (PMC5384069) |
| --- | --- | --- |
| T-test | 11.3 to 11.5 s | 12.2 s |
| Illinois run | 18.1 to 18.2 s | 19.1 s |
| Backwards | 69 hundredths of forwards | about 70 |

Running the players round hats found what matches had hidden: they ran backwards as fast as forwards, slid round corners, took the hats of the Illinois run too fast and swung wide, got up without their hands, and turned the kicking foot upside down for a moment in every shot. Those are mended.

Three minutes of each drill with a ball. No figures were found for how many should come off, so the bounds in the check are supposed.

| Drill | What comes off |
| --- | --- |
| Passes round a square, taken down and given back, in pairs, round a triangle | 120 of 120, 61 of 62, 45 of 47, 70 of 71 |
| Balls headed back into the hands | 43 of 43 |
| Attackers stopped, one on one | 10 of 12 |
| Crosses met | 5 of 11 |
| Shots a keeper saves, of those saved or let in | 6 of 15 |

The second seven showed more. After a tackle two people stood through each other, face to face: people now take more room in front than to the side. In a throw the front foot came off the ground, which Law 15 forbids. A keeper dived for a shot eight metres away. Whoever won a ball stood still with it.

Measured step by step, the drills showed heads thrown up to 320 mm further in one fiftieth of a second than in the one before, when somebody set off, turned or bumped. Three things mended it, and they hold for any body that is moved by blending: a push off a foot builds up over 60 ms and does not start whole; a lean follows the push as a damped weight does, with the push limited before it and not the lean after it; and how fast a bone turns can only grow so much from step to step, least of all in the trunk. A hand or a foot that is to point exactly the other way needs a half turn chosen for it, or it stays as it was.

`check.sh game` holds it to: the ball agreeing with keel-sport's, never gaining, and staying in the net; the net settling back to within 140 mm; six matches with believable numbers of shots and goals; the drills' times and counts above, nobody running over a hat, and nobody standing in somebody else; planted feet that hold; no hips that jump, and no heads or hands that are flung.

## Limits

- The nearest bodies are simplified to about 40,000 triangles, and it shows in faces and sleeves close to.
- The only sound is the whistle: no crowd, no ball. The referee works alone, with no assistants on the lines and no cards, and holds no whistle that can be seen; how far off they stay and when they run is supposed. Hands do not close round the ball. A person who steers perfectly beats the other side easily.

- **A move plays at the speed it was written, whoever does it.** What training makes somebody able to do (`training/doing`) is not asked yet.
- Moves are written right-footed, and a dive to the keeper's left. `moment_of(b,which,ms,true)`, or 50 more than a move's number, gives the other side.
- Keepers have no gloves.
- Sizes, faces and numbers are made up. No club's, league's or maker's mark is here, and nobody is real.

## Papers

- Nunome and others, ISBS 2020: side-foot kicks at three levels of effort, eight university players.
- Shinkai and others, ISBS 2008: how long foot and ball touch.
- Kellis and Katis 2007, PMC3786235: a review of soccer kicks.
- Brown and others, ISBS: the long throw-in; Linthorne and Everett 2006: at what angle to let go.
- PMC7739625 and PMC7739716: how ten elite keepers dive, and what each leg does. Only their summaries and tables were used.
