# Lifting, and stretching afterwards

Any Keel person can be put under a bar. What they can lift, how fast it goes and where it slows down come from their own muscles, their training and the weight of their limbs, not from a drawn movement played at a set speed.

```
Able who=...;                                   training/able.cap: a body and what training has made of it
Lifted l=lift_of(who,LIFT_SQUAT);               or _DEADLIFT, _BENCH, _LEG_PRESS, _LUNGE, _PULL_UP, _CHIN_UP, _CURL
int most=l.most();                              the most they can lift once, grams
Reps set=l.set_of(most*80/100,5,flat_out(),1500);   as many of five as they manage, going down in 1,500 ms
Moment_ m=set.at(1200);                         that long in: l.place(m.q).rig(body) for the bones, m.pulls for how hard each muscle works
Placed_ p=stretched_at_(body,STRETCH_CALF,800); six stretches, 0 standing to 1000 as far as they go
```

| File | What it holds |
|---|---|
| `named.cap` | the lifts and stretches, and the sizes that body and gym agree on |
| `../lib/squats.cap` | the squat, the lunge and any stance with one foot in front, for every sport and not only the gym |
| `places.cap` | where the whole body is at each height of the other lifts: feet to the floor or the sled, hands to the bar, balance found |
| `../training/lifts.cap` | what the muscles make of it: the most, the speed, the slowing, tiredness from one repetition to the next |
| `../lib/stretches.cap` | front and back of the thigh, calf, front of the hip, chest, back of the arm |
| `gym.cap` | a plain gym and its equipment; no maker's |
| `who.cap` | the invented man of the film |
| `programs/lift_checks.cap` | everything below, held |
| `programs/lift_plan.cap`, `programs/workout.cap` | the film: what the muscles do, then the pictures of it |

## How a lift is worked out

The body goes along one path for each lift. At 49 places on it the turning force that each joint needs is worked out for the body and for the load, standing still, speeding up and swinging round. What each joint can give comes from `lib/brawn.cap`: the muscles' sizes, lengths, levers and speeds, times what training has taught the nerves. That is the legs and back in every lift, and the arms in the pull-up and the curl. A stretched muscle's own pull is counted. The bar then moves as whatever is left over makes it: muscles take 45 ms to come on, give a little more straight after being stretched, and tire.

A lifter can also push sideways on a bar, or push the feet apart, with nothing moving. How much of that helps is searched for at every height.

## Against what has been measured

`lift_checks` prints PASS and FAIL for what must hold, and NOT YET where the lift differs from the studies by more than a quarter. A quarter is our margin. The man checked is 1.81 m and 97 kg after five years of lifting, stronger than the average of some of the studies.

| | Here | Measured |
|---|---|---|
| Squat, most for body weight | 1.59 | 1.44, 80 men [1] |
| Squat, mean speed at 60 and 80 parts in 100 of the most | 0.74 and 0.58 m/s | 0.95 and 0.67 m/s [1] |
| Squat, hip, knee and trunk at the bottom | 110, 121 and 49 degrees | 112, 125 and 49 degrees [2] |
| Squat, height where it sticks | 227 mm up | 240 mm up [2] |
| Bench press, most for body weight | 0.99 | 1.24 [3] |
| Bench press, mean speed at 60 | 0.63 m/s | 0.76 m/s [4] |
| Bench press, mean speed at 80, how far the bar goes, height where it sticks | 0.49 m/s, 405 mm and, **not yet**, 94 mm | 0.47 m/s [4]; 373 mm, 186 mm [3] |
| Bench press, repetitions with 73, 81 and 88 parts of the most | 10, 7 and, **not yet**, 5 | 10, 6 and 3 [5] |
| Deadlift, most for body weight | 1.45 | 1.81 [6] |
| Deadlift, mean speed at 60 and 80 | 0.71 and 0.59 m/s | 0.80 and 0.57 m/s [6] |
| Deadlift, hip and knee at the floor | 112 and 76 degrees | 91 and 85 degrees [7] |
| Deadlift, how far the hips are behind the bar in the first fifth, in a man of 1752 mm | 304 mm | 286 mm [11] |
| Deadlift, most for body weight, a man of 1670 mm and 77 kg trained the same | 1.87 | 1.82, in twenty of 1670 mm and 76 kg [14] |
| Deadlift, how far that man's hips are behind the bar as it leaves the floor | 295 mm | 279 mm, give or take 52 [14] |
| Leg press at 45 degrees, most for body weight | 3.5 | about 3.4 [8] |
| Pull-up, most with the body's own weight, for body weight | 1.32 | 1.50, give or take 0.34 [9] |
| Lunge, front knee and hip at the bottom, with a step as long as the leg | 95 and 97 degrees | 96 and 98 degrees [12]; 123 and 100 degrees in a lunge whose step was not measured against the leg [10] |

No study was found to hold the most of a chin-up or a curl to: here he chins 30 kg more than himself, where his pull-up is 31, and curls 56 kg in the two hands.

Every lift and stretch is also gone over by `lib/possible.cap` for joints past their range, anything too fast, and one part of the body inside another, and must already be within what `lib/limits.cap` lets a body do, so that it is drawn as it was worked out and the bar is where the hands are. Each of the four leg stretches makes the muscle it is for longer than it is standing.

## Ours, not measured

- In the chin-up, the turning strengths of the shoulder and elbow, each one number scaled by muscle and training. With `lib/brawn.cap`'s arm muscles in their place the same man falls 12 kg short of chinning himself: near the top his elbows are bent 130 degrees, where the biceps is too short to pull hard.
- How wide a grip is. The studies give it in widths between the points of the shoulders, which we take as 236 thousandths of a man's height and 224 of a woman's: 415 and 365 mm in a [survey of the US Army](https://tools.openlab.psu.edu/publicData/ANSURII-TR15-007.pdf), over heights of about 1756 and 1629 mm, which we have not checked in the report.
- Why the big lifter's deadlift is on the weak side for his weight: mostly that he is big. A man of 1670 mm and 77 kg with the same training lifts as much as twenty powerlifters of that size did in competition, at the 1999 Special Olympics World Games [14]; the paper gives their mean load, 138 kg, give or take 49, and does not say whether it was each one's most. What runs out first is the back of the thigh as the bar leaves the floor, with the hip bent 112 degrees, and then the back.
- The lunge was held beside photographs of people lunging with weights and without: the step was far too short, so the knee was out past the toes. Men asked to step as far as the leg is long keep the shin nearly upright [12], and people left to choose step about 54 parts in 100 of their height ([Riemann 2013](https://pubmed.ncbi.nlm.nih.gov/23584319/), summary). How far the trunk leans, 12 degrees at the bottom, is ours: coaches ask for anything from upright to 20.
- How the deadlift is stood: feet 370 mm apart, toes out 15 degrees and hands 630 mm apart in men of 1670 mm [14], scaled by height. His knees are bent 76 degrees at the floor, less than the 85 of one study [7]; another's lifters had their thighs 44 degrees from level [14], which is higher in the hips than ours. His back is bowed about 16 degrees there. No muscle was changed for any of this.
- How far a bar draws his shoulders out after his arms: 45 mm at the floor and 9 at the top. A shoulder can go some 35 degrees forward of square [15], which on a collarbone of 160 mm is about 90 mm; how much of that a heavy bar takes was not found. `Stance.drawn_out` does it for any body, and `lib/limits.cap` stops it at 35 thousandths of height.
- The bend of the bar is a steel rod's, worked out from its thickness: about 6 mm at the hands before the plates leave the floor with his most on it. Where the plates' weight hangs, 700 mm out, is ours.
- Where a deadlift starts from: body and bar together over the front of the foot, 110 mm ahead of the ankle. No study of that was found. It was moved forward from 82 mm so that the hips come nearer to where they were measured behind the bar [11], and we stopped short of the measured distance rather than put him on his toes.
- The grips and stances, how quickly somebody lowers a bar, and how fast they tire.
- The weights in the film: about three quarters of his most, and nothing added on the pull-up bar. The film holds a stretch for three seconds; the usual advice is 10 to 30 seconds, two to four times.

## Sources

Marked (summary) where only the paper's summary was read. The others were read through a tool's account of the full text, so check a number against the paper before using it elsewhere.

1. Sánchez-Medina and others, 2017, https://doi.org/10.1055/s-0043-102933
2. Larsen and others, 2021, squat, https://doi.org/10.3389/fspor.2021.691459
3. Larsen and others, 2021, bench press, https://doi.org/10.3389/fspor.2020.637066
4. Martínez-Cava and others, 2019, https://pmc.ncbi.nlm.nih.gov/articles/PMC6873133/
5. Larsen and others, 2022, https://doi.org/10.3390/ijerph192114238
6. Benavides-Ubric and others, 2020, Journal of Sports Science and Medicine 19(3):452, https://pmc.ncbi.nlm.nih.gov/articles/PMC7429441/
7. Lee and others, 2018, https://doi.org/10.1016/j.jesf.2018.08.001
8. Conceição and others, 2016, https://doi.org/10.1080/02640414.2015.1090010
9. Muñoz-López and others, 2017, https://doi.org/10.1123/ijspp.2016-0657 (summary)
10. Gao and others, 2022, https://doi.org/10.3390/bioengineering9070272
11. Shoji and others, 2025, thirteen men, table 2, https://doi.org/10.3389/fspor.2025.1682991
12. Effects of step lengths on biomechanical characteristics of lower extremity during split squat movement, 2023, twenty men, tables 1 and 2, https://doi.org/10.3389/fbioe.2023.1277493
13. Németh and Ohlsén, 1985, the inner thigh's lever, https://doi.org/10.1016/0021-9290(85)90005-3 (summary)
14. Escamilla and others, 2001, Biomechanical analysis of the deadlift during the 1999 Special Olympics World Games, conventional style, https://ojs.ub.uni-konstanz.de/cpa/article/view/3819/3538
15. Rettig and others, 2015, eight people, https://doi.org/10.1186/s12891-015-0840-7
