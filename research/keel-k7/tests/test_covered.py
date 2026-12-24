#!/usr/bin/env python3
"""Where there is cloth there is no skin: nobody at the party, none of the crew and none of eight people made up at random has a piece of
skin coming through what they have on.
The first number is how many pieces would, without the rule, so that a rule that did nothing could not pass."""
import subprocess, sys
from pathlib import Path
K = Path(__file__).resolve().parents[1]
rows = [[int(x) for x in l.split()[1:]] for l in subprocess.run([str(K / "build/party-native"), "covered"], capture_output=True, text=True, check=True).stdout.split("\n") if l]
assert len(rows) == 14 + 8 + 8, len(rows)
assert sum(r[1] for r in rows) > 500, "nothing came through even without the rule: is it being looked for?"
for who, _, ruled in rows: assert ruled == 0, f"{who}: {ruled} pieces of skin come through"
print(f"OK {len(rows)} people (14 guests, 8 crew, 8 at random): {sum(r[1] for r in rows)} pieces of skin would have come through; none does")
