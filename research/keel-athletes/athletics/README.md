# Keel athletics

Track and field, by the shared Keel people. The rule is the one the swimmers and gymnasts follow: **no time, distance or speed is
written down**. They come out of a body, what its muscles can do, and Newton's laws, and are then held beside published studies.

So far: a flat-out sprint from the blocks and its training (strides, high knees, A skips, heel flicks); the long jump from three steps
to eighteen; the high jump, with scissors and short run-ups; the shot put, standing and after a glide; and the high hurdles, with low hurdles and walkovers before them.

## The sprint

`lib/sprint.cap` works a run out one push of the ground at a time, from four rules:

1. A leg's joints turn only so hard. The more folded the leg, the less it pushes the ground with.
2. A leg straightens only so fast, and pushes less the faster it does.
3. The push passes through the middle of the body, near enough, or the runner would topple. To push forward they must be ahead of
   their feet.
4. The other leg has to come round before it can land. The push must hold them up for that long, and what is left over is all there
   is to go faster with.

So somebody low and slow puts nearly all of a push into going forward, and the faster they go the less is left, until none is. That
is their top speed. The blocks are the same legs under the same rules, with both feet down. Each leg is that person's own: its
length, its muscle, its fat to carry, its training and how tired it is, from `../training`.

`Sprint` and `Legs` are sealed. Three programs in `refused/` try to write down a time nobody ran, faster running, or stronger legs,
and the compiler refuses each.

### What was fitted, and what came out

These were **fitted**, by a throwaway Python script outside the repository: how hard and how fast legs work, how much leverage is left
when a leg is nearly straight, three for how high the body rides early and late, and how much the back leg gives in the blocks. Where
the foot lands and leaves at speed was fitted to world championship finalists [9]. Agreement on steps 3, 9 and 19 and on the speed out
of the blocks is therefore **no evidence**. How long a leg takes to come round was read off the same runners, and how much earlier in a
step sprinters push hardest is taken from [10]. Everything marked "came out" was not aimed at.

Fourteen invented sprinters, nine men and five women as in the group measured:

| | Ours | Measured |
|---|---|---|
| **Steps 3, 9, 19** (fitted) | | 28 trained sprinters [1] |
| foot down, ms | 144, 108, 94 | 152 ± 13, 116 ± 11, 102 ± 9 |
| in the air, ms | 81, 113, 128 | 79 ± 15, 107 ± 12, 125 ± 15 |
| length, m | 1.31, 1.85, 2.17 | 1.32 ± 0.09, 1.86 ± 0.14, 2.21 ± 0.20 |
| speed, m/s | 5.66, 8.24, 9.70 | 5.72 ± 0.23, 8.37 ± 0.38, 9.74 ± 0.48 |
| share of the push going forward, % | 32, 14, 6.6 | 31 ± 3, 13.5 ± 2, 4.2 ± 1.6 |
| out of the blocks at, m/s | 3.10 | 3.36 [2] |
| **Came out** | | |
| 60 m without the reaction, s | men 6.93, women 7.68 | 6.92 ± 0.13, 7.71 ± 0.18 [1] |
| pushing on the blocks for, s | 0.32 | about 0.35 [3], 0.42 [2] |
| 10 to 20, 20 to 30, 30 to 40 m, men, s | 1.14, 1.03, 0.99 | 1.15, 1.04, 1.04 [4] |
| the same, women | 1.25, 1.15, 1.10 | 1.24, 1.15, 1.12 [4] |
| men's steps to 100 m | 46 | 44.5 to 45.7 [5] |
| 2 m/s of wind behind, s | **0.15 (too much)** | about 0.10 for men [6] |

From the gun, these men run 100 m in 10.6 to 10.9 s and the women in 11.8 to 12.4 s.

### What is wrong, or chosen

- Wind helps half as much again as it should. Near top speed our runners have too little push in hand, so a small change in the air
  matters too much. It is printed by the checks and was not tuned away.
- A little too much of the push still goes forward at step 19, and feet are down about 8 ms too briefly throughout.
- Nobody slows in the last 30 m as much as real sprinters do.
- A finish is judged by the chest. Ours is timed by the middle of the body, a few hundredths later.
- The run is worked out as one weight on two legs: arms and trunk carry no swing of their own, and there are no bends yet.
- Chosen, not measured of our people: a reaction of about 0.155 s (the mean of eight finalists [7]) with a spread of our own; and
  the set position, 0.54 and 0.82 m behind the line, from published means [2, 7].

## The whole body

`lib/sprinting.cap` puts every bone where the run needs it. The middle of the body's weight, worked out from every part as it lies,
follows the physics to 2 mm, and a planted foot stays where it came down. The hips, knee and ankle of the standing leg follow from
those two. How the trunk leans, how high the free knee comes and how the ankle rolls are chosen near what was measured; the arms are
by eye. `programs/sprinting_checks.cap` passes every moment to `../lib/possible.cap`.

Known wrong: in mid-step the standing knee is bent about 64 degrees, where sprinters show about 42 [11]; the thigh is 11 degrees back
as the foot leaves; and in four runners' first 5.4 s there is one moment when a hip goes faster than anybody's was measured to.

## Training

Everybody goes through their training as well as the race, because a drill shows what a race hides. `strides`, `drilled` and `skipping`
in `lib/sprint.cap` use the same legs and rules. One **effort** serves both legs: so much of the standing leg's strength, and so much of
the pull on the free one, which then comes round more slowly by the root of it. Strides take the least effort that keeps the speed up.
Nothing was fitted to these figures, for 40 runners of all kinds [12]:

| Strides at | Foot down, ms: ours | Measured | Steps a second: ours | Measured |
|---|---|---|---|---|
| 5 m/s | 185 | 186 | 3.04 | 3.13 |
| 6 m/s | 160 | 158 | 3.28 | 3.44 |
| 7 m/s | 139 | 138 | 3.48 | 3.75 |
| 8 m/s | 111 | 123 | 3.76 | 4.06 |

Above 8 m/s strides come too easily and the foot is down too briefly: use `sprint`. How high the thigh comes and how far the knee folds
in skips and high knees, and how often an A skip comes round, are given, from 12 college sprinters [13]. How hard each drill is done is by eye.

What the drills showed, now put right:

- One term in the body's path was counted twice while a foot was down, so everybody sank about twice as far as their push allows. A
  race's times did not show it, because the term is nothing at both ends of a step.
- The foot snapped flat on landing, faster than an ankle can. It now gives quickly at first and then slower.
- The free thigh stopped short behind them and did not come high enough in front.

Together these took the moments no real joint could manage in the race from about 25 to 1.

## The long jump

`lib/leap`: `long_jump(p,18,seed)` runs somebody up on the sprint's legs, takes them off the board with one push, and lands them in the sand. Every
distance, speed and angle comes out of the leg: two bones, a muscle that pulls harder while it is being stretched, a tendon, a heel, and a calf that has to
lift it. They try every place and every straightness for the foot and keep what takes them farthest, as practice does. Nothing pushes in the air.

One number was fitted, the strength of the muscles, to one man's competition jumps (15). The muscle's and tendon's shape are Seyfarth's (16).

| | ours | measured |
|---|---|---|
| a man at 10.4 m/s, distance (fitted) | 7.92 m | 7.89 (15) |
| his knee as the foot lands, and at its most bent | 170, 138 degrees | 167 (15), 141 (17) |
| his time on the board | 112 ms | 127 (15) |
| the angle he leaves at | 19.1 degrees | 21.2 (15) |
| women after 18 steps: speed, distance | 8.91 m/s, 6.33 m | 9.07, 6.53 (18) |
| at the speed one reaches after 10 steps: distance, speed upwards | 6.06 m, 2.63 m/s | 6.26, 2.84 (18) |
| angle after 8 steps, and after 12 | 21.2, 19.6 degrees | 23.1, 19.7 (19) |
| how much straighter the knee lands after 12 steps than 3 | 20 degrees | 14 (19) |

**Training first.** Jumps are done from 3, 10 and 18 steps. The short ones showed what a full one did not: drawn on a whole body, the foot on the board slid 15 cm.
A leg with its heel down is some 18 cm shorter than one on tiptoe, and the physics had been given the tiptoe length throughout. With a heel, a calf that can only lift so
much, and a toe that trails when the push is over, the foot stays put to 3 mm, the time on the board went from 88 to 112 ms and the angle from 17 to 19 degrees.

**Wrong.** They leave a little too flat, and from three steps much too flat (21 degrees against 26.7). Ten steps from a standstill bring a woman to 8.0 m/s, not 8.6; many jumpers walk into it,
which may be why. **By eye:** the hang in the air, the arms, how the foot rolls, and how well they hit the board. Turning over in the air is not worked out.

### The sand

`research/keel-physics/lib/sand` is a pit of it, for anything to land in. How hard it pushes back is Katsuragi and Durian's law [27], with nothing in it of ours. What is pushed out of the way is thrown or shoved aside,
in the shares of the two parts of that push; it falls, and slides wherever it is steeper than sand lies. Every grain is kept. Balls dropped into it go in a quarter deeper than an older law from the same laboratory says [28],
and leave craters on average nine tenths as wide, though heavy balls from low down leave them only half as wide. Nothing was fitted to either.

`lib/pit` is somebody coming down in it: the feet, the rest of them, and a leg between that gives. They hold with their legs as hard as makes the best mark, as they choose how to take off. `lib/sandy` then takes every part of the body, as it is drawn,
through the pit. A man after 18 steps comes in at 9 m/s and is still again in 0.28 s, 0.7 m on: the heels plough 0.23 m and stop, the hips pass over them, and he goes down on to his knees. The hole is 0.2 m deep when the sand has run back.

**What it showed.** The landing was drawn by eye before, and looked well enough. Put in sand, the hips sat down 17 cm behind the heels, and a jump is measured to the nearest mark. Held up by the legs they pass over, and the heels' mark is the one that counts.
After only three steps the two men still sit down behind their heels, by up to 0.27 m, for they reach out as far as in a long jump; our short jumps are measured to the heels all the same, and that is wrong.

**Not known.** The law was measured with dry grains, things at least twice as heavy as the sand, and falls of less than a metre, straight down. A person is lighter than that, comes in along the pit, and the pit is raked and damp. We found nobody who measured the hole a jumper leaves.
**By eye:** how hard legs can hold, the size of what meets the sand, which way and how fast sand is thrown, how the air slows it, and its colours.

## The shot put

`lib/put`: `standing_put(p,seed)`, feet in place, which is how everybody learns it, and `glide_put(p,seed)` across the circle, which is how it is done in competition. Right-handed.

**Nothing was fitted to a shot.** What somebody can give is `Able`'s throw, which was set on the arms of baseball pitchers. Out of it comes the work of lifting the thrower from the crouch,
of lifting the shot, and of whatever speed the thrower still has as it goes, all three taken from the drawn body; the shot and the forearm behind it get what is left. They let go at the
angle that sends it farthest. The poses were set by eye and by the joint angles that were measured, and they matter: legs that are still moving when the arm strikes cost over a metre.
They were worked on with these results in view, so the figures below are a fair test of the strength and not a blind one of the whole.

| after a glide | ours | measured |
|---|---|---|
| world class men (1.95 m, 124 kg): speed, angle, height, distance | 12.72 m/s, 40, 2.28 m, 18.65 m | 12.66, 39.4, 2.27, 19.18 (20) |
| how far they push the shot, and for how long | 1.60 m, 0.26 s | 1.46, 0.29 to 0.35 (21) |
| college men, college women | 16.1, 13.8 m | 16.9 (2.5), 15.2 (2.8) (22) |
| what the glide adds to a standing throw, light men | 6 per cent | 5 (23) |
| and light women | 9 per cent | 11 (23) |

**Training first.** The standing throw was built and checked first, and the glide put in front of it. What checking it showed: a foot drawn on the ball turned with the shin above it and slid 4 cm while the
hips drove; the timing let nobody move for the first third of the push and then turned them at 10,000 degrees a second; and hips that rose with the arm instead of before it took a metre and a half off every throw.

**Wrong.** The drawn hand is going up at 26 degrees as it lets go, not 40. The thrower is still moving at 1.7 m/s then, not 1.2 (20). Light men throw 11.4 m where three measured ones threw 9.0; ours have trained for five years.
**By eye:** the poses, that the push grows along the way, the timing of the glide, and what they do after it. Nobody fouls, and nobody spins.

## The discus

`lib/discus`: `standing_discus(p)`, feet in place, which is how it is taught, and `turning_discus(p)`, one and a half turns across the circle. Right-handed. `lib/disc` is how it flies.

**The flight** was given only a wind tunnel's lift and drag at each angle to the air (33). That paper prints the two under each other's names; we use them the way round that physics has them. **Nothing was fitted**, and it was tried with how measured throwers let go:

| let go as | ours | measured or worked out by others |
|---|---|---|
| twelve of the world's best: 23.66 m/s, 35 degrees, 1.91 m | 61.4 m | 64.55 (36) |
| twelve national throwers: 21.94 m/s, 36 degrees, 1.62 m | 52.5 m | 53.18 (36) |
| 24 m/s, 39.4 degrees, 1.73 m | 63.3 m | 63.2, another simulation (37) |
| a wind of 5 m/s in the face, or from behind | 3.6 m farther, 2.9 m less | farther into the wind (38) |

It leaves out the discus rolling over as it flies, and the drag of its spin.

**The throwers** give what the same throwing strength gives a shot, less the same work, and what their turning body carries into the last push.

| turning | ours | measured |
|---|---|---|
| college men: speed and distance | 19.2 m/s, 40.1 m | 19.89 (1.13), 42.08 (4.89) (35) |
| from the left foot landing to letting go | 0.26 s | 0.24 (35) |
| how high they let go | 1.54 m | 1.69 (0.15) (35) |
| the same men, feet in place | 32.8 m | not compared |

The angles between shoulders and hips, the leans and the times of the phases were set from (34) and (35), so those are given and not results.

**Training first.** The standing throw came first. Checking the turn found the trunk wound past where it stops, an ankle bent too far as the right foot left, and one thigh passing through the other in the air.
The shoulders were measured 68 degrees behind the hips; our trunk stops at 55, so the arm trails by the rest.

**Wrong.** The best man throws 48.4 m at 21.1 m/s, where the best were measured at 64.55 and 23.66: ours is far short, and we do not know why. They let go at 40 degrees, not 35. A turning foot wanders up to 29 mm.
**By eye:** where the feet go, and what is done after it. Nobody fouls. No finished photograph has been looked at yet.

## The hurdles

`lib/hurdle`: `hurdles(p,high_hurdles(),seed)` is a race on the sprint's own legs: eight steps, over, three steps, over. Only the rules' numbers are given: where the hurdles stand, how high, and how many steps between.
The rest has to fit. A sprinter's own steps are too long for a man between hurdles, so the free leg comes round quicker, down to a least, and past that he pushes for less. Going over, the push that throws somebody up also slows them,
the more the harder it has to be. `lib/over` is how the body lies as it goes over, and `lib/walkover` the drill.

| eight men over 1.067 m, eight women over 0.838 m | ours | finalists (24) |
|---|---|---|
| **fitted:** men's time | 13.29 s | 13.27 |
| **fitted:** how long men are on the ground as they take off | 105 ms | 100 (25) |
| **read off them, and so no test:** highest point, share of height, men and women | 0.721, 0.674 | 0.71, 0.67 |
| **and:** time in the air, which follows from how high they land | 0.35, 0.28 s | 0.33, 0.28 |
| step over the hurdle, men | 3.70 m | 3.80 (0.13) |
| from the foot to the bar, men and women | 2.23, 1.99 m | 2.24, 2.09 |
| men's speed as they leave | 8.8 m/s | 8.7 to 9.0 (25) |
| men's speed upwards as they leave | 1.9 m/s | 1.8 to 2.35 (25) |

**Training first.** *Walkovers*: over a row of low bars, slowly. Where they press on the ground passes from foot to foot, and the body goes where it has to for that, so they are never out of balance. *Low hurdles*: five, lower and closer.
What the drills and the whole body showed: a bar higher than about half a leg cannot be walked over by keeping level, for with both feet down it is between the thighs; over a low bar a runner who only just clears it is
down again before they reach it; the arm went through the following thigh until it was swept wide of it; and a landing leg measured from the middle of the body, and not from the hip, was on the ground for a hundredth of a second.

Nothing touches a bar, no joint goes past where joints stop and no part is inside another, over eight hurdles by two men and two women.

**Wrong.** Women come down 0.75 m past the bar, not 1.07, so their step over it is 2.8 m and not 3.16. Their race takes 13.5 s against 12.76, and only 1.2 s longer than their flat 100 m, where about 1.4 is usual: ours are slower runners than finalists.
The first step after a hurdle is too long for men (1.8 m, not 1.4) and the second too short (1.6, not 2.0). Men are on the ground 60 ms as they land, not 80. For a hundredth of a second at take-off and landing the knee, the ankle or an arm turns faster than anybody's was measured to.
No hurdle is ever hit or knocked over.
**By eye:** the shape over the bar, the arms, and the pace and rhythm of the walkover.

## The high jump

`lib/flop`: `high_jump(p,seed)` goes off the long jumper's leg, with the strength fitted there and nothing refitted, and over on the back. `lib/curve` is the run-up: the sprint's own steps bent round a curve that tightens from 12 m to 7 (32), leaning in as that curve
takes, lower over the last two steps, with a quick last one. In the air they turn with what every part of them had as the foot left, and that stays to the last figure (Keel gymnastics' `lib/aloft`). When to arch, when to fold and how to
come up out of the lean is practice: they try many ways and keep the one that clears the most without landing on the neck. The bed is foam that pushes back on whatever sinks in it, and `lib/bed` draws the dent.

**Given:** how fast they come in, 7.61 and 6.70 m/s, and which way they are going as the foot lands and leaves (29, 30). Off this leg they would go higher still faster, and real jumpers do not run so fast; we cannot say why.

| two men and two women | ours | finalists (29, 30) |
|---|---|---|
| bar cleared, men and women | 2.20, 1.93 m | 2.25, 1.95 |
| highest the middle of the body goes | 2.44, 2.10 m | 2.33, 2.01 |
| speed upwards as they leave | 4.63, 4.1 m/s | 4.64, 3.96 |
| on the ground, men | 170 ms | 160 to 169 |
| knee as the foot lands, and bent furthest, men | 159, 136 degrees | 163, 140 |
| the same, women | 157, 135 | 163, 139 |
| middle of the body as they leave | 1.35, 1.25 m | 1.33 to 1.35, 1.25 |

**Training first.** *Short run-ups*: at 5.0, 6.5 and 7.6 m/s a man clears 1.73, 1.98 and about 2.2 m. *Scissors*: over it sitting up, one leg and then the other, and down on the feet; at the same speed they clear 6 to 18 cm less than the flop.
What the drills and the whole body showed: the foot that jumps slid 11 cm under a body turning over it, until the knee was let turn between the hips and the foot; legs brushed on the curve until a foot in the air leaned in with the leg;
an arm swung back for the jump goes through the hips unless it is kept in front, as many jumpers keep it; and a slow jumper has to take off close to the bar.

No part touches the bar, a foot on the ground stays where it came down to 5 mm, no joint goes past where joints stop and no part is inside another.

**Wrong.** The middle of the body is 0.77 to 0.81 m high as the foot lands and was measured at 0.88 to 0.90, so they run in too low. Women are on the ground 174 ms, not 150. Men leave with 3.2 m/s along, not 4.3: the leg costs them too much speed.
They rise higher than finalists and clear no more, so their shape over the bar is worse: 17 to 24 cm of what they rise is lost, against 6 to 8. The last step's flight is 80 ms, not 50. The thigh, knee and ankle of the jumping leg turn faster than anybody's was measured to for a few hundredths of a second.
The bar never shakes or falls, and everybody jumps off the left foot.
**By eye:** the poses, how far the trunk leans, how low they go before the jump, how the foam gives, and how far down a head may be as they land.

## Sources

Most were read as web pages through a summarising reader, not in print.

1. Trained sprinters at steps 3, 9 and 19: *Journal of Sports Sciences* 2020, Swansea University repository, cronfa54476.
2. Cavedon and others 2019, 42 sprinters in the blocks, PMC6436800.
3. Milanese and others 2014, PMC4135065.
4. Haugen and others 2019, doi 10.1371/journal.pone.0215551. Their clock starts differently, so only differences are compared.
5. Maćkała and Mero 2013, PMC3661886.
6. Linthorne 2016, doi 10.3390/sports4020029; Mureika, arXiv physics/0006057, gives the same.
7. Bezodis and others 2019, eight finalists over 60 m, doi 10.3389/fspor.2019.00023.
8. The rules a sprint obeys, and how pushes turn as speed grows: Morin 2012, doi 10.1007/s00421-012-2379-8; Rabita 2015,
   doi 10.1111/sms.12389; Samozino 2016, doi 10.1111/sms.12490 (found through PubMed).
9. Bissas and others 2022, world championship finalists, doi 10.1111/sms.14068.
10. Clark and Weyand 2014, doi 10.1152/japplphysiol.00174.2014.
11. Nine sprinters at full and 95 per cent speed, ISBS conference archive, Konstanz, article 6610. The free thigh's 76 degrees: *Frontiers in Sports and
    Active Living* 2025, 1535798.
12. Clark, Meng and Stearne 2020, doi 10.1242/bio.053546: their lines for time on the ground and step rate against speed.
13. Cappadona 2013, an undergraduate thesis at Sacred Heart University: A skips and B skips. That knees do in heel flicks as in a sprint: a University
    of Limerick thesis on running drills, 19823143.
14. Shares of weight and where each part's middle is: de Leva 1996.
15. Bridgett and Linthorne 2006, doi 10.1080/02640410500298040: one man with a best of 8.30 m, at many speeds.
16. Seyfarth, Blickhan and van Leeuwen 2000, *Journal of Experimental Biology* 203, 741. The ankle's strength: Stefanyshyn and Nigg 1998, as told in ISBS archive 4749.
17. Lees, Derby and Fowler, six finalists of 1991, ISBS archive 2855.
18. Short approach jumps beside competition ones, one woman of the first rank, ISBS archive 6954.
19. Nemtsev and others, seven jumpers from 3, 8 and 12 strides, ISBS archive 6066.
20. Mastalerz and Sadowski 2022, doi 10.3390/ijerph19031751.
21. Dessureault 1978 and Tsirakos and others 1995, as Willwacher and others 2011 give them, ISBS archive 4865.
22. Judge and others 2013, 53 American college throwers, PMC5466404. The means are of their best throws, by glide or spin.
23. Howard, Conway and Harrison 2015, three men and three women, ISBS archive 6363.
24. Hanley and others 2021, the finals of the 2017 world championships in London, men's sixth hurdle and women's fifth, https://doi.org/10.3389/fspor.2021.704308. Heights 1.87 and 1.68 m, times 13.27 and 12.76 s, on average.
25. Two of the fastest men, one hurdle each, https://www.mdpi.com/2076-3417/10/9/3302.
26. World Athletics competition rules: 13.72 m to the first hurdle and 9.14 m between for men, 13.00 and 8.50 for women, ten of them; rule 22 for how a hurdle is made.
27. Katsuragi and Durian 2013, https://ar5iv.labs.arxiv.org/html/1304.4212: how hard grains push back on a ball dropped into them.
28. Uehara, Ambroso, Ojha and Durian 2003, https://arxiv.org/abs/cond-mat/0301549: how deep and how wide the craters are.
29. Nicholson and others 2024, https://doi.org/10.3389/fspor.2024.1352725: the men's high jump final at the 2018 World Indoor Championships.
30. Frontiers in Sports and Active Living 2022, https://www.frontiersin.org/articles/10.3389/fspor.2022.873526/full: men and women at the 2017 World Championships.
31. Dapena, https://ojs.ub.uni-konstanz.de/cpa/article/view/2670/2502: what the curve is for, and where the turn over the bar comes from.
32. Tan and Yeadon 2005, https://core.ac.uk/download/288388479.pdf: the radius of the curve, and how far jumpers lean.
33. Lift and drag of a discus at 25 m/s, https://core.ac.uk/download/304002879.pdf.
34. Twenty-five men, how long each phase lasts, https://ojs.ub.uni-konstanz.de/cpa/article/view/2239/2095.
35. Eight men of 1.78 m and 110 kg, PMC8708368.
36. Twelve of the world's best beside twelve national throwers, https://core.ac.uk/download/235627791.pdf.
37. A simulation of the flight, https://link.springer.com/article/10.1007/s12283-025-00513-8.
38. ISBS conference archive, Konstanz, article 3294: sizes of a discus, and that a headwind helps.

## Building

`check.sh`, after `make native`. `leap_table.cap` prints jumps, `leap_strip.cap` draws one with a wooden figure and `jumpers.cap` photographs one. `programs/sprint_table.cap WOMAN BORN` prints one runner's steps, `drills_table.cap` the drills;
`hurdlers.cap` photographs a hurdler; `high_jumpers.cap` a high jumper, with `$RACING $LEAP $(leaving no_turf $FLYING) $FLOP lib/bed.cap`, which is too big for the native compiler and is built through C; `discus_throwers.cap` a discus thrower; `sprinters.cap` makes a picture, and `sprint_strip.cap` and `drill_strip.cap` a strip of moments with a wooden figure.
