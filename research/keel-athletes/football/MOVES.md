# The moves

Done means drawn, and passing `check.sh`.

| Move | Constant | State |
|---|---|---|
| Running with the ball | `FOOTY_CARRY` | done |
| Running bounce | `FOOTY_BOUNCE` | done |
| Ground ball at pace | `FOOTY_GROUND_BALL` | done |
| Chest mark on the lead | `FOOTY_CHEST_MARK` | done |
| Overhead mark | `FOOTY_OVERHEAD_MARK` | done |
| Contested mark, leaping | `FOOTY_CONTESTED_MARK` | done, one player |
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
| Spoil, smother, shepherd, bump, fend off | | to do |
| Side step, balk, spin | | to do |
| Umpires: throw-up, boundary throw-in, signals | | to do |
