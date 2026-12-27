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
- `breathing.cap`: when somebody breathes, how deep and how fast, and the breath taken for a move. `Able.puffing()` says how hard they are breathing, and only running and resting change it.
- `roles.cap`: ready-made players and umpires. A role is only a height, a build, some years of practice and a week of training. No strength or speed is written down.
- `frame.cap`: the only file that touches `Physique`, so a change to Keel's bodies is a change here and nowhere else.

## Why a move beyond the athlete cannot be written

An effort is a share of that person's own best, and there is nothing above all of it. Strength, speed and skill are sealed inside `Able`, and only training, rest, tiredness and age change them. What somebody did is sealed inside `Doing`, and only `does` makes one. So a kick harder than she can kick is not caught by a check: there is nowhere to put it. `refused/` holds ten programs that try, and `check.sh` requires the compiler to refuse each one for the reason on its first line.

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
| Stretching loosens adults as much whatever their age, sex or training, and no more past ten minutes a week; the stiffest gain most | According to PubMed, [Ingram 2024](https://doi.org/10.1007/s40279-024-02143-9) (not read in full), 189 studies |
| After 55 a hip bends 6 degrees less every ten years in men and 7 in women, and a shoulder lifts 5 and 6 less | According to PubMed, [Stathokostas 2013](https://doi.org/10.1155/2013/743843) (not read in full), 436 people |
| Lifting weights loosens joints about as much as stretching does. Not counted: how far our joints go already has an athlete's room in it | According to PubMed, [Alizadeh 2023](https://doi.org/10.1007/s40279-022-01804-x) (not read in full), 55 studies |
| How a squad differs: 22 women of one AFLW club, 169.8 cm (spread 6.7), 66.0 kg (6.7), 20.5% fat (4.2), scanned without the head | [McCaskie 2022](https://doi.org/10.3389/fspor.2022.963946), found through PubMed |
| Elite netballers by place, height, weight and fat, from goal shooters of 181.2 cm, 80.1 kg and 30.0% to centres of 167.6 cm, 64.7 kg and 26.3% | [Sinclair 2020](https://doi.org/10.17159/2078-516X/2020/v32i1a6545), 77 South African women, found and read by the netball thread |
| 23 men of one AFL club, aged 21 and over: 187.4 cm (6.7), 86.1 kg (7.6), 11.1% fat (2.0) | [Veale 2010](https://doi.org/10.1123/ijspp.5.4.509), found through PubMed |

**No two alike.** `born` decides how tall somebody is, how heavy they begin, how broad their shoulders and hips are and how long their legs, how well they take to lifting, and how lean they settle when they train. The last is theirs from birth: two women who do the same week for years can end at 15% and 26% fat, and both have earned it. Eighty four women and eighty four men, twelve in each place on a football ground, come out with the means and the spreads of the two squads above, and the checks hold them there. Of the women's lean weight only the soft part was measured, 47.6 kg; here it is their weight less their fat, 52.5. The spreads in shoulder, hip and leg are by eye. A long leg takes longer to come round, so a very tall man no longer outruns everybody.

**Fitted, and then predicted.** Three numbers were set so that men kick, bowl and serve as fast as was measured. Nothing was set for women. What comes out for them is a kick of 19.9 m/s where 18.9 was measured, and a ball bowled at 28.7 m/s where 27.9 was measured. Both are inside one spread, and both are on the high side.

**Chosen here, not published.** That an hour of stretching a week gives a third of a dancer's looseness, about 10 degrees at the hip, most of it in six weeks, and that the rest takes years of ten hours; that it goes again as slowly. How muscle is shared among the eleven groups beyond the upper and lower body; how many hours make somebody half as skilled as they could be (800); how much one move helps another like it (a third); how large the timing errors are; how much of the legs' work ends as height in a leap; and how much people differ from birth.

## Breathing

Every blow has a breath in it. They breathe in while they get ready, stop a quarter of a second before the ball is met with the trunk firm, hold it for half a second, and let it go. Running, a breath begins as a foot lands, and there is a whole number of steps to each. How hard they breathe follows the work by most of a minute, and goes on afterwards while they pay back what they ran on credit. Somebody who has to puff has less breath to spare for the next kick, so it is shallower, less firm and slower.

| What | Taken from |
|---|---|
| At their hardest, men who cycle at the top breathe 183 litres a minute, 63 breaths; men who do not train, 136 litres and 49 breaths. Both take a little under half of all the air they can move in each breath | Folinsbee and others 1983, Med Sci Sports Exerc 15(6), 503 to 509 (not read in full), found through PubMed |
| Trained women at their hardest: 52 breaths a minute of 2.05 litres | [Kipp 2024](https://doi.org/10.1249/MSS.0000000000003403) (not read in full), nine runners, found through PubMed |
| Steps to a breath: 3, 4, 5, 6 or 8, most often 4 at a steady run; breathing in takes 40% of a quiet breath and 50% of a hard one | [Harbour 2022](https://doi.org/10.3389/fphys.2022.813243), a review, found on the web |
| Breaths change over at the same moments of the step, and each footfall moves a little air of its own, a tenth of it in all (not drawn yet) | [Daley 2013](https://doi.org/10.1371/journal.pone.0070752), 14 people, found on the web |
| Tennis players breathe in as they get ready, and ten of fifteen then hold it for about half a second around the ball | [Raasch 2025](https://doi.org/10.1002/ejsc.70088), 15 ranked players, found on the web |
| From about half of full effort, people take a deeper breath than usual before a lift | [Kawabata 2010](https://doi.org/10.1007/s00421-009-1344-7), 21 men, found on the web |
| A grunt adds 3.8% to the speed of a tennis ball and 9% to the force of a kick | [Tennis, J Strength Cond Res 28(7), 2014](https://umimpact.umt.edu/en/publications/grunting-in-tennis-increases-ball-velocity-but-not-oxygen-cost/) (not read in full), ten players; [Sinnett 2018](https://doi.org/10.1371/journal.pone.0192939), 20 fighters; both found on the web |
| Breathing is back to rest two to four minutes after hard climbing | [Callender 2021](https://doi.org/10.1139/apnm-2020-0566) (not read in full), 11 climbers, found through PubMed |

**Chosen here, not published.** That a firm breath is worth 3.8% of a blow: a grunt was measured, not a held breath. How deep the breath before a kick is; how much of it somebody out of breath can spare; and how slowly breathing follows the work. The size of the lungs is not kept here: it is `lungs_of` in `lib/breath`, the same lungs the chest and belly are drawn by, so there is one figure for a person and not two.

```
Breath w=breath_of(p,d,e);     // when and how deep
w.fills(a.lungs,ms);           // an Athlete or a Borne: the pose after this is drawn with that much air in it
r.breathes(w.air(ms));         // or straight onto a Rig, for a pose from Played
```

## What it does not do well

- A jump shot, a netball shot and a spin pass are written so that the hand is already slowing when it lets go, so trying harder adds little.
- Injury, pain, heat and illness are not here. Keel's medical model is separate and stays so.
- Throwing and hitting were set on grown professional men, so untrained people are the least certain.

Running goes at the athlete's own speed: `does` with the running movement builds the steps for that speed, so a tired or slower athlete takes different steps and not the same ones played slowly.

[`MOVES.md`](MOVES.md) is the one list of every move, what it was checked against and what is still by eye. `check.sh` one folder up runs all of the checks.
