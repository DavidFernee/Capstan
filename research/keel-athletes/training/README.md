# Training and ability

What somebody can do follows from two things: the body they have and the training they have done. This folder is where Keel's athletes get both.

```
Able p=key_athlete(Grown.Woman,KEY_FORWARD,3);          an invented player; the last number says which
Doing d=does(p,sport(DROP_PUNT),effort(800),7);         her own go at a drop punt, at eight tenths of her best
Hit h=d.hit();                                          how fast her foot was going, and which way
a.pose=d.at(ms);                                        what she looks like doing it
```

- `able.cap`: a person. Lifting, sprinting, running and practice change eleven muscle groups, how hard and how fast each one pulls, the heart and lungs, fat, and skill at each move.
- `doing.cap`: one person's own go at a movement from `lib/moves.cap`. The swing, the steps and the leap take the time that person's body can do them in, and the pose, the place and the speed of the ball follow from that.
- `roles.cap`: ready-made players and umpires. A role is only a height, a build, some years of practice and a week of training. No strength or speed is written down.
- `frame.cap`: the only file that touches `Physique`, so a change to Keel's bodies is a change here and nowhere else.

## Why a move beyond the athlete cannot be written

An effort is a share of that person's own best, and there is nothing above all of it. Strength, speed and skill are sealed inside `Able`, and only training, rest, tiredness and age change them. What somebody did is sealed inside `Doing`, and only `does` makes one. So a kick harder than she can kick is not caught by a check: there is nowhere to put it. `refused/` holds nine programs that try, and `check.sh` requires the compiler to refuse each one for the reason on its first line.

A miss is not a dice roll laid over a perfect move. The release comes a few thousandths of a second early or late and the face a little open or shut, by an amount set by practice, effort and tiredness, and the ball goes where the hand or foot was then really going.

**What this does not cover yet.** `played(body,movement)` in `lib/moves.cap` still plays a movement at the speed it was written, for anybody. It is there because it is what `does` is built on. Until the sports go through `does`, a program that uses `played` alone is showing a technique, not an athlete.

## Where the numbers come from

Papers marked "(not read in full)" were read as an abstract, or as a summary of one.

| What | Taken from |
|---|---|
| How fast anybody runs is how hard they push the ground, not how quickly a leg comes round; top speeds from 6.2 to 11.1 m/s | [Weyand 2000](https://doi.org/10.1152/jappl.2000.89.5.1991) (not read in full), found through PubMed |
| Share of weight that is muscle: about 38% in men and 31% in women, with women holding more of theirs below the waist | [Janssen 2000](https://doi.org/10.1152/jappl.2000.89.1.81) (not read in full), found through PubMed |
| Men and women gain muscle and leg strength at the same rate from the same training | [Roberts 2020](https://doi.org/10.1519/JSC.0000000000003521) (not read in full), found through PubMed |
| More lifting a week builds more muscle, with less for each extra hour | [Schoenfeld 2016](https://doi.org/10.1080/02640414.2016.1210197) (not read in full), found through PubMed |
| Much running holds back strength and quickness gained by lifting | [Wilson 2012](https://doi.org/10.1519/JSC.0b013e31823a3e2d) (not read in full), found through PubMed |
| Strength holds for about three weeks without training, then goes | [McMaster 2013](https://doi.org/10.1007/s40279-013-0031-3) (not read in full); [Bosquet 2013](https://doi.org/10.1111/sms.12047) (not read in full) |
| Aerobic fitness gained in twenty weeks, and how widely people differ in it | [Bouchard and Rankinen 2001](https://doi.org/10.1097/00005768-200106001-00013) (not read in full) |
| A sprint above the pace that can be held spends a store that comes back with rest | [Skiba 2012](https://doi.org/10.1249/MSS.0b013e3182517a80) (not read in full), found through PubMed |
| Women's muscle gives less of its strength at speed: elite women's sprinting force, top speed and power are 9%, 12% and 22% below men's | [Haugen 2019](https://doi.org/10.1371/journal.pone.0215551) |
| Harder effort is less steady, because the noise in a muscle grows with its pull | [Harris and Wolpert 1998](https://doi.org/10.1038/29528) (not read in full), found through PubMed |
| Tired players sprint more slowly but keep most of their foot speed in a kick | [Coventry 2015](https://doi.org/10.1080/02640414.2014.1003582) (not read in full) |
| A professional man's foot at the ball: 26.5 m/s, spread 2.5. A professional woman's: 18.9, spread 1.2 | [Peacock 2017](https://doi.org/10.1080/02640414.2016.1266015) (not read in full); women, 15 professionals, [Cust 2019](https://doi.org/10.5220/0008066300320037) |
| Fast bowling: men 34.9 m/s, spread 1.7; women 27.9, spread 1.4 | [Felton 2019](https://doi.org/10.1080/02640414.2018.1522700) |

**Fitted, and then predicted.** Three numbers were set so that men kick, bowl and serve as fast as was measured. Nothing was set for women. What comes out for them is a kick of 19.9 m/s where 18.9 was measured, and a ball bowled at 28.7 m/s where 27.9 was measured. Both are inside one spread, and both are on the high side.

**Chosen here, not published.** How muscle is shared among the eleven groups beyond the upper and lower body; how many hours make somebody half as skilled as they could be (800); how much one move helps another like it (a third); how large the timing errors are; how much of the legs' work ends as height in a leap; and how much people differ from birth.

## What it does not do well

- A jump shot, a netball shot and a spin pass are written so that the hand is already slowing when it lets go, so trying harder adds little.
- Injury, pain, heat and illness are not here. Keel's medical model is separate and stays so.
- Throwing and hitting were set on grown professional men, so untrained people are the least certain.

Running goes at the athlete's own speed: `does` with the running movement builds the steps for that speed, so a tired or slower athlete takes different steps and not the same ones played slowly.

[`MOVES.md`](MOVES.md) is the one list of every move, what it was checked against and what is still by eye. `check.sh` one folder up runs all of the checks.
