# The moves

Done means drawn, and passing `check.sh`.

| Move | Constant | State |
|---|---|---|
| Running with the ball | `FOOTY_CARRY` | done |
| Running bounce | `FOOTY_BOUNCE` | done |
| Ground ball at pace | `FOOTY_GROUND_BALL` | done |
| Chest mark on the lead | `FOOTY_CHEST_MARK` | done |
| Overhead mark | `FOOTY_OVERHEAD_MARK` | done |
| Contested mark, leaping | `FOOTY_CONTESTED_MARK` | done, one player; two below |
| Diving mark | `FOOTY_DIVING_MARK` | done |
| Handball on the run | `FOOTY_HANDBALL` | done |
| Handball taken on the run | `FOOTY_HANDBALL_TAKEN` | done |
| Drop punt on the run | `FOOTY_DROP_PUNT` | done |
| Set shot | `FOOTY_SET_SHOT` | done |
| Snap | `FOOTY_SNAP` | done |
| Banana | `FOOTY_BANANA` | done |
| Torpedo | `FOOTY_TORPEDO` | done |
| Kick off the ground | `FOOTY_OFF_GROUND` | done |
| Tackle: from the front, the side and behind, both players with weight | `tackled`, recorded in `takes/` | done |
| Ruck: running leap at a throw-up, body on body, boundary throw-in, tap | `ruck`, recorded in `takes/` | done |
| Bump, hip and shoulder, both players with weight | `bumped`, recorded in `takes/` | done |
| Spoil | `FOOTY_SPOIL` | done, one player; two below |
| Smother | `FOOTY_SMOTHER` | done, one player |
| Shepherd | `FOOTY_SHEPHERD` | done, one player |
| Fend off | `FOOTY_FEND` | done, one player |
| Side step, balk, blind turn | `FOOTY_SIDE_STEP`, `FOOTY_BALK`, `FOOTY_BLIND_TURN` | done |
| Umpire's throw-up, boundary throw-in | `FOOTY_THROW_UP`, `FOOTY_THROW_IN` | done |
| Umpires' signals, fifteen | `UMPIRE_…`, listed below | done |
| Signals for a mark, play on, advantage, fifty metres | | to do: the handbooks only picture them |
| Contested mark, held or spoiled, two players with weight | `pack`, recorded in `takes/` | done |
| Standing in front in a marking contest, holding ground with the body | | to do |
| Ball spilled out of a tackle | `tackled_with`, recorded in `takes/` | done |
| Handball got away in a tackle, from the front or the side | `tackled_out`, recorded in `takes/` | done |

Umpires' signals, in `moves/signals.cap`. Hands are open, because the four fingers curl together. Flags are for the match to draw.

| Umpire | Constants |
|---|---|
| Field | `UMPIRE_CLEAR_GOAL`, `UMPIRE_CLEAR_BEHIND`, `UMPIRE_NO_SCORE`, `UMPIRE_HIGH`, `UMPIRE_IN_THE_BACK`, `UMPIRE_HOLDING_HER`, `UMPIRE_HOLDING_THE_BALL`, `UMPIRE_TRIP`, `UMPIRE_END_OF_QUARTER` |
| Boundary | `UMPIRE_OUT_OF_BOUNDS`, `UMPIRE_ON_THE_FULL`, `UMPIRE_TOUCHED`, `UMPIRE_LAST_DISPOSAL` |
| Goal | `UMPIRE_TWO_FLAGS`, `UMPIRE_ONE_FLAG` |
