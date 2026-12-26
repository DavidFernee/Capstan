# Every move, checked against what has been measured

One list of what Keel's athletes do, what each move was checked against, and what has not been checked yet. A move is **checked** when a program holds it to published figures and fails if it drifts. Everything else was written by eye.

| Move | State | Where | Held to |
|---|---|---|---|
| Running, 2.5 to 9 m/s | checked | `run_at`, `lib/gait.cap` | time on the ground, time of a step, knee and thigh angles, speed |
| Sprinting, to 10.6 m/s | checked to 9 m/s | `run_at` | the same; above 9 m/s only the timing is measured |
| Setting off from a stand | feet and ground checked; timing by eye | `sets_off` | no figures found yet for the first steps of a field player |
| Stopping hard | checked | `stops` | time, distance, how far the braking knee gives |
| Turning a corner, 90 degrees | partly | `steps` | how far the chest tips, how long the feet are down; the standing knee bends about 90 degrees where 63 was measured |
| Jump off both feet, and landing | checked | `jump_up` | time down and up, time in the air, knee at landing and at its deepest |
| Golf, baseball and hockey strokes | grip, stance and speed checked | `holding/` | see `holding/README.md` |
| Drop punt, with its run-up | checked; the arms, and when the ball is let go, by eye | `drop_punt`, `lib/sports.cap`, by way of `Goer.kicks` | last step, speed coming in and at the ball, both knees, how fast the knee opens, speed of the foot |
| Leap off one foot at a run | checked | `Goer.leaps`, `lib/gait.cap` | how long the last foot is down, how far its knee gives and how straight it leaves, how far the hips go up |
| Mark, at a run | the leap is checked; the arms, and the free knee, by eye | `high_mark`, `lib/sports.cap` | the leap, and both hands over the head at the ball. Marks against another player are the football moves' own |
| Handball | by eye | `lib/sports.cap` | |
| Shot at goal: a still ball, from a stand | checked; the arms, and how the body leans away, by eye | `instep_kick`, `lib/sports.cap` | speed and angle coming in, where the standing foot goes, both knees, how far back and out the thigh goes, speed of the foot |
| Header, at a run | checked; the arms by eye | `jump_header`, `lib/sports.cap` | the leap, how far the body arches before the ball, legs nearly straight at it |
| Fast bowling | checked; the arms, and what follows the ball, by eye | `fast_bowl`, `lib/sports.cap` | speed coming in, the time from foot to foot and on to letting go, the last stride (1.36 m for a man of 1.88 m, at the short end of what was measured), the front knee, how far the trunk comes forward and leans aside, the straight arm |
| Cover drive | by eye here; the cricket library has its own | `lib/sports.cap` | |
| Serve, forehand | by eye here; the tennis library has its own | `lib/sports.cap` | |
| Netball passes, catch and shot | the netball library has its own, with its own checks | `netball/lib/moves.cap` | |
| Spin pass, jump shot, spike | by eye | `lib/sports.cap` | |
| Walking, jogging backwards, shuffling sideways, getting up | not made here yet | | |

Next, in this order: throwing, then the jump shot, spike and spin pass.

## Where the figures come from

Found through PubMed unless it says otherwise, and read in full unless marked.

| What | Taken from |
|---|---|
| Running at 3.5, 5.2, 7.0 and 9.0 m/s: 1.31, 1.47, 1.75 and 2.18 strides a second; each foot down 0.243, 0.188, 0.145 and 0.118 s; which muscles pull, and how hard | [Dorn 2012](https://doi.org/10.1242/jeb.064527), nine runners. A [correction](https://doi.org/10.1242/jeb.075051) to it was published, which we have not read |
| Running at 2.5, 3.5 and 4.5 m/s: strides, how far apart the feet land, and the angles of hip, knee and ankle | [Fukuchi 2017](https://doi.org/10.7717/peerj.3298), 28 runners |
| Elite sprinters: men 10.6 m/s with each foot down 0.090 s, women 9.6 m/s and 0.095 s | [Murphy 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8580521), 38 sprinters |
| Thigh 34 degrees back to 64 forward at top speed in team players; how far in front the foot lands | [Clark 2025](https://doi.org/10.3389/fspor.2025.1535798), found on the web |
| How far somebody travels while a foot is down hardly changes with speed: about 0.97 m | [Clark 2020](https://doi.org/10.1242/bio.053546), 40 people |
| Stopping from 7.05 m/s: 1.97 s, 6.87 m, about seven steps; the first braking knee bends to 93 degrees | [Lin 2025](https://doi.org/10.1002/ejsc.70014), 32 men |
| Turning through 90 degrees: 4.6 m/s in, 3.3 out; the last foot down 0.31 s and planted 0.31 m to the side; the trunk tips 15 to 27 degrees | [Dos'Santos 2021](https://doi.org/10.1007/s40279-021-01448-3), 61 men |
| Landing from their own jump: knee 19 to 22 degrees as the toes touch, 69 to 80 at the deepest | [Mancini 2022](https://doi.org/10.1016/j.smhs.2022.07.003), eight women |
| A standing jump: down for 0.53 to 0.58 s, up for 0.36 to 0.37 | [Seki 2023](https://doi.org/10.5114/jhk/159285), twelve men |
| A drop punt at goal from 30 m: last step 1.42 m; standing knee 23 degrees as the foot lands and 38 to 48 at the ball; kicking knee folded to 116, bent 64 to 69 at the ball and opening at 1430 to 1540 degrees a second; foot 18.0 to 19.4 m/s | [Blair 2020](https://doi.org/10.1371/journal.pone.0241969), 18 young men, found on the web |
| A drop punt for distance: 3.4 m/s as the standing foot lands, which stays down 0.27 s; that knee gives from 22 to 49 degrees; foot 22.4 m/s | [Ball 2012](https://ojs.ub.uni-konstanz.de/cpa/article/view/5164), conference paper, found on the web |
| Women's: standing knee 37 degrees and kicking knee 51 at the ball, foot 18.9 m/s | [Cust 2019](https://www.scitepress.org/PublishedPapers/2019/80663/80663.pdf), 15 players, found on the web |
| A shot at a still ball: kicking knee 24 degrees and standing knee 45 at the ball, thigh 20 out to the side, standing foot 33 cm beside the ball | [Scurr and Hall 2009](https://pmc.ncbi.nlm.nih.gov/articles/PMC3761486), seven men, found on the web |
| Coming in at 3.3 m/s | [Augustus 2021](https://doi.org/10.1080/02640414.2021.1929008) (not read in full), eleven semi-professionals |
| The foot at the ball: 19.0 m/s | [Augustus 2024](https://doi.org/10.1016/j.jbiomech.2023.111920), twenty semi-professionals, found on the web |
| Hip up to 29 degrees back in the backswing; the knee opens at up to 1720 degrees a second | [Kellis and Katis 2007](https://pmc.ncbi.nlm.nih.gov/articles/PMC3786235), a review, found on the web |
| Fast bowling: front knee 13 degrees bent as the ball leaves; the trunk comes forward 31 degrees from the front foot landing; the front leg planted 36 degrees off upright; ball 34.9 m/s | [King 2016](https://doi.org/10.1080/02640414.2015.1069375), 20 elite men |
| Hips going 5.5 m/s as the back foot lands, 3.7 as the front one does and 2.5 as the ball leaves; 0.18 s from foot to foot and 0.07 to the ball; last stride 1.54 m; the trunk leaning 26 degrees aside | [The influence of technique and physical capacity on ball release speed, J Sports Sci 2021](https://opus.lib.uts.edu.au/handle/10453/151967), 20 men, found on the web |
| 0.22 s from foot to foot and 0.11 to the ball | [Alway 2024](https://doi.org/10.1080/14763141.2024.2394804), eight men, found on the web |
| A leap off one foot at a run: that foot down 0.233 s, its knee giving to 41 degrees and 5 as it leaves, the body going up 0.72 m from 7.9 m/s | [Sugiyama 2014](https://pmc.ncbi.nlm.nih.gov/articles/PMC4234967), 27 basketball players, found on the web |
| The same from a shorter run: 3.5 to 4.5 m/s in | [Tai 2026](https://doi.org/10.3390/life16010160), 25 students, found on the web |
| A header: hips open to 35 degrees past straight as the body arches | [Becker 2017](https://doi.org/10.3390/sports5010010), 29 players, found on the web |
| A header: legs all but straight at the ball, the head still gaining speed | [Kristensen 2002](https://ojs.ub.uni-konstanz.de/cpa/article/view/726/648), five skilled players, conference paper, found on the web |

**Not measured, and by eye:** how the arms swing and how far the elbows bend; how much the chest turns against the hips; the thigh and knee at speeds between the ones above; how the toes point in the air.
