# Keel athletics

Track and field, by the shared Keel people. The rule is the one the swimmers and gymnasts follow: **no time, distance or speed is
written down**. They come out of a body, what its muscles can do, and Newton's laws, and are then held beside published studies.

So far: the physics of a flat-out sprint from the blocks.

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

Seven numbers were **fitted**, by a throwaway Python script outside the repository: how hard and how fast legs work, how much
leverage is left when a leg is nearly straight, three for how high the body rides early and late, and how much the back leg gives in
the blocks. Agreement on steps 3, 9 and 19 and on the speed out of the blocks is therefore **no evidence**. How long a leg takes to
come round was read off the same runners. Everything marked "came out" was not aimed at.

Fourteen invented sprinters, nine men and five women as in the group measured:

| | Ours | Measured |
|---|---|---|
| **Steps 3, 9, 19** (fitted) | | 28 trained sprinters [1] |
| foot down, ms | 143, 109, 96 | 152 ± 13, 116 ± 11, 102 ± 9 |
| in the air, ms | 82, 113, 127 | 79 ± 15, 107 ± 12, 125 ± 15 |
| length, m | 1.32, 1.86, 2.19 | 1.32 ± 0.09, 1.86 ± 0.14, 2.21 ± 0.20 |
| speed, m/s | 5.68, 8.26, 9.76 | 5.72 ± 0.23, 8.37 ± 0.38, 9.74 ± 0.48 |
| share of the push going forward, % | 31, 14, 6.9 | 31 ± 3, 13.5 ± 2, 4.2 ± 1.6 |
| out of the blocks at, m/s | 3.17 | 3.36 [2] |
| **Came out** | | |
| 60 m without the reaction, s | men 6.92, women 7.63 | 6.92 ± 0.13, 7.71 ± 0.18 [1] |
| pushing on the blocks for, s | 0.32 | about 0.35 [3], 0.42 [2] |
| 10 to 20, 20 to 30, 30 to 40 m, men, s | 1.14, 1.03, 0.98 | 1.15, 1.04, 1.04 [4] |
| the same, women | 1.25, 1.14, 1.09 | 1.24, 1.15, 1.12 [4] |
| men's steps to 100 m | 45 | 44.5 to 45.7 [5] |
| 2 m/s of wind behind, s | **0.16 (too much)** | about 0.10 for men [6] |

From the gun, these men run 100 m in 10.6 to 10.9 s and the women in 11.8 to 12.4 s.

### What is wrong, or chosen

- Wind helps half as much again as it should. Near top speed our runners have too little push in hand, so a small change in the air
  matters too much. It is printed by the checks and was not tuned away.
- A little too much of the push still goes forward at step 19, and feet are down about 6 ms too briefly throughout.
- Nobody slows in the last 30 m as much as real sprinters do.
- A finish is judged by the chest. Ours is timed by the middle of the body, a few hundredths later.
- The body is one weight on two legs here: arms and trunk carry no swing of their own, and there are no bends yet.
- Chosen, not measured of our people: a reaction of about 0.155 s (the mean of eight finalists [7]) with a spread of our own; and
  the set position, 0.54 and 0.82 m behind the line, from published means [2, 7].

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

## Building

`check.sh`, after `make native`. `programs/sprint_table.cap WOMAN BORN` prints one runner's steps.
