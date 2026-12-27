# Every move, checked against what has been measured

One list of what Keel's athletes do, what each move was checked against, and what has not been checked yet. A move is **checked** when a program holds it to published figures and fails if it drifts. Everything else was written by eye.

| Move | State | Where | Held to |
|---|---|---|---|
| Running, 2.5 to 9 m/s | checked | `run_at`, `lib/gait.cap` | time on the ground, time of a step, knee and thigh angles, speed |
| Sprinting, to 10.6 m/s | checked to 9 m/s | `run_at` | the same; above 9 m/s only the timing is measured |
| Setting off from a stand | step time, time down, time in the air and lean of the first three steps checked against measured players, a man and a woman; how high the knee is driven and how the arms swing, by eye | `treads_of`, `lib/footwork.cap` | the first steps are 5 to 15 percent shorter than measured; nobody has yet been held beside a photograph. Somebody getting up off the ground says `no_run_until`, so that they are up before they drive off |
| Stopping hard | checked | `stops` | time, distance, how far the braking knee gives |
| Turning a corner, 90 degrees | partly | `steps` | how far the chest tips, how long the feet are down, how far the knee they turn on bends. The knee of the step before bends more, 90 degrees; that it bends more was measured, how much was not found |
| Jump off both feet, and landing | checked; how far the toes bend is by eye | `jump_up` | time down and up, time in the air, knee at landing and at its deepest; heels, then ball, then toes leave the ground, and ball before heel coming down |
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
| Overarm throw, off two running steps | checked; the free arm, and what follows the ball, by eye | `throw_`, `lib/sports.cap` | the stride, the times from foot to foot and on to letting go, the front knee, how fast the hips and then the chest turn, the elbow, how far the arm lies back, how far the trunk comes forward and leans aside |
| Jump shot | checked; the free arm by eye | `jump_shot`, by way of `jumped_` | knee, hip and elbow at the deepest, how fast knee and elbow open, how high the ball is let go, how high the heels are, the time it takes |
| Take-off from two feet at a run, one after the other | checked | `Goer.leaps_off_two`, `lib/gait.cap` | speed coming in, the last two steps, both knees, how fast they open, how far the hips go up |
| Spike | checked; the free arm by eye | `spike` | the take-off, how far the trunk leans and the arms go back before it, the elbow, how far the upper arm is lifted and lies back |
| Spin pass, at a run | checked; the turn of the wrists by eye | `spin_pass` | how high the head is, the elbows, how fast the hands go |
| Shuffling sideways, 1 to 4 m/s, setting off, changing direction and stopping | order of the feet, time down and the turning knee checked; arms, trunk, how far apart the feet go and how long a stride takes, by eye | `shuffle_at`, `shuffled`, `lib/shuffle.cap` | which foot lands where and when both are down or off the ground, how much of the body the measured pushes hold up, how long the turning foot is down and how far its knee gives |
| Going any way while facing any other: backwards, sideways, on the slant, and changing from one to the next | feet, knees, thighs and the rise of the hips checked backwards and sideways; arms, and speeds between those measured, by eye | `treads`, `going_there`, `gone`, `lib/footwork.cap` | how long a step takes, how long a foot is down, where the toes land and leave, how far a knee folds and a thigh swings, that no foot slides and no knee flicks |
| Squat, deadlift, bench press, leg press, lunge, pull-up, chin-up, curl | the muscles move the bar; checked, and what does not match yet is listed; grips and stances by eye | `lift_of`, `lifting/` | the most for body weight, mean speeds, angles at the bottom, where the bar slows, how many repetitions: see `lifting/README.md` |
| Six stretches after lifting | that the muscle is lengthened, and that a body can do it, are checked; the poses by eye | `stretched_at_`, `lib/stretches.cap` | |
| Twelve yoga poses and eight Pilates exercises | joints, balance and the floor are checked for six builds; three against measured angles, four beside photographs, the rest by eye (`floor/README.md`) | `yoga_at`, `lib/yoga.cap`; `pilates_at`, `lib/pilates.cap` | moving from one to the next by the muscles |
| Walking forwards, 0.7 to 2 m/s | checked; the ankle, and slower than 0.9 m/s, by eye | `going_there`, `lib/footwork.cap` | the knee as the heel comes down, as the weight comes on and in the air; how far the thigh goes; how long a foot is down; how far the hips tip, turn, sway and rise; how far the arms swing |
| Walking made by the muscles, 0.8 to 1.7 m/s, each person their own way | checked | `stride_of`, `lib/stride.cap`; `own_walk`, `lib/walked.cap` | hip, knee and ankle beside measured people of the same sex, age, height and weight; speed; the floor carrying half of them on each foot; which muscles work when; a heavy body on a small, old person's muscles does not get far |
| Running made by the muscles, 2.6 to 3.5 m/s (at 3.8 most run unevenly, and go as measured runners do instead), each person their own way | partly | `run_of`, `lib/stride.cap`; `own_walk_and_run`, `lib/walked.cap`; `keel_own_strides`, `research/keel/doors/strides.cap` | beside measured runners the hip is 6 to 9 degrees out, the knee 8 to 13 and the ankle 4 to 6; speed; the floor carrying half of them on each foot, and at its hardest 2 to 3 times their weight; both feet off the ground; no limp; when the calf and the hamstrings work. The knee folds to between 88 and 97 degrees as the leg comes through, and theirs to between 95 and 104 at the same speeds |
| How the trunk goes with the legs, running | hips' tip and chest's turn checked, women's and men's apart; when each comes, and the elbows, by eye | `going_there` | how far the hips tip and the chest turns; how far forward the trunk is |
| Getting up from face down, by the arms, and off into a sprint | feet, hands, knees and ground checked; order and timing by eye | `rises`, `rising_there`, `lib/rising.cap` | hands and feet that are down stay where they are; nothing goes into the ground; no joint jerks |
| Going round marks: speeding up, braking, corners, weaving; the head into a corner first | time round a course checked | `course`, `round_it`, `illinois_run`, `lib/errand.cap` | the time soccer players take over the Illinois run; how near a hat they pass; the hardest they push |
| Training: eleven drills with witches hats (30 m sprint, T-test, Illinois run, 5-0-5, 5-10-5, box, weave, shuttles, back away and run on, zigzag, spider run), for any sport to load | times and hats checked; a foot is down all through every turn right round; what no body can do is counted, and may not come back (none over twenty-two sessions, one over twelve starts from however their feet were left, `gone_from`, from 103, and now counting stops and turns harder than the ground allows, which were not seen before) | `trained_on`, `trained_round`, `lib/drills.cap` | the foot that turns them is down for about 0.3 s, and measured ones for 0.39 to 0.52; an ankle goes too quickly in a hard change to the side; arms pass close to a high thigh in a hard stop; only the T-test and the Illinois run have times of real people beside them |
| A cut by itself, 20 to 180 degrees at any speed, off the outside foot | how long that foot is down checked | `cut_at`, `lib/errand.cap` | turning right round, the foot is down 0.31 to 0.38 s and 0.42 to 0.52 is measured; the trunk's lean; a dodge with no turn |
| Which way they face and look, and how fast they can go that way | best speed backwards checked; when they turn, and how often they look round, by eye | `bearing`, `share_of_best`, `lib/bearing.cap` | backwards 0.7 of forwards, sideways 0.45 |
| Getting up from flat on the back: one hand pushes, the other reaches, up through a lopsided squat | the way filmed adults most often did it, and how long it takes; no part of it is anything a body cannot do, in five men and women from 52 to 104 kg, by either hand; when each part comes, by eye | `up_off_the_back`, `lib/off_the_back.cap` | nobody is off balance once the hand has left; the pushing hand and the feet stay where they are put; how high the head and hips are; the other ways people do it (rolling over first, sitting straight up) are not made |
| Out of breath, bent over with the hands on the knees | the hands stay where they rest while the chest goes, the weight stays over the feet, nothing no body can do; how far they bend is by eye | `hands_on_knees`, and from wherever they have stopped `bends_where_they_stand`, `lib/spent.cap`; every `KeelRunner` does it unprompted once it stands still breathing at seven tenths of its hardest or more, until that is down to half, and says so with `when_spent` if a sport has another way; `gets_breath_back` asks for it | hands on hips, walking it off and lying down are not made |
| Getting up from the side: up on the elbow and over the hip, the upper leg stepping across, and on as from the back | nothing no body can do, five people, either side; all of it by eye | `up_off_the_side`, `lib/off_the_side.cap` | nobody was found who measured it |
| Getting up from face down, by hands and knees, and staying there: the hips go back over the knees, one foot steps through, and they rise over it with a hand on the thigh | nothing no body can do, five people, either foot; hands that push and the knee they kneel on stay where they are; all of the timing by eye | `up_off_the_front`, `lib/off_the_front.cap` | nobody was found who measured the order |
| Up again by themselves after any move that leaves them on the ground: on the back, the front, either side or sitting, rolled a little, arms and legs anywhere, facing any way | nothing no body can do, five people and thirty ways of lying, drawn as a game draws them; how they gather themselves is by eye | `up_again`, `and_up_again`, `lib/up_again.cap`; every athlete's `performs` and `plays`, unless the sport says `KeelWhenDown.StaysDown`; `gets_up` asks for one, in `research/keel/doors/athletes.cap` | from the front they take a few steps and pull up; from their knees, and with somebody's help, are not made; nor is the fall itself: a sport brings its own |
| Front crawl | checked; hip roll, breath and head by eye; the stroke lengthens too little as they slow | `swimming/` | speed, strokes a minute, metres a stroke, elbow, depth of the hand, toes, what the kick adds, pull on a rope: see `swimming/README.md` |
| Front crawl in the sea, looking up to see the way, breathing in waves | checked; big waves and a raised head slow them too little; how far the face turns up is ours | `swimming/lib/open_water.cap` | speed kept in waves of 200 and 400 mm and with the head up: see `swimming/README.md` |
| Racing dive, push off a wall, tumble turn | checked; off the block too slow and off the wall too fast; going into the stroke not made | `swimming/lib/walls.cap` | time on block and wall, speeds, where the head goes in, how deep, push: see `swimming/README.md` |

`lib/footwork.cap` is what a game should use: it takes a path and a facing and gives the whole stance at every moment, and it has the same
names as `football/game/gait.cap`, whose legs were drawn by eye and swung forwards even when going backwards. Going backwards at 3.4 to
4.3 m/s its thighs swing 56 to 60 degrees where 38 to 42 were measured, people differing by 9.6: about two of those, so at the top of what
people do. The feet are held to where and for how long real ones are down, and that asks for more thigh than the average measured.
Setting off hard, one foot holds and pushes while the other comes through, the steps are shorter and quicker by up to four tenths, the trunk leans in and rises again as the push falls away, following it over about a fifth of a second as something heavy does, and the knee drives up in front. Stopping hard, the steps shorten and quicken by up to a quarter, and the hips stay above 43 percent of height: by eye.
Looked at beside slow-motion film of two people running backwards and one forwards (watched only, nothing kept): backwards, the foot went by too high at an easy pace,
and the knee now folds less there; forwards, the real runner leaned a little further than ours do.
Players in a game hardly ever run backwards for more than a step or two: past about 1.8 m/s they turn their hips and run, with the head round to the ball.

Walking can now be made by the muscles. `stride_of` lets a body of seven parts fall, swing and be stopped by the floor, and the only thing that moves it is the pull of
nine muscles in each leg, no stronger or quicker than that person's. They learned it by trying: what is learned is when to push and how strongly to answer when a joint is not where it was meant, the trunk tips
or they go too fast. Everybody uses the same learning, and still walks their own way, because their muscles, their weight and their legs are their own.
Running is made in the same way, from 2.6 to 3.8 m/s (`run_of`), aiming at the joints of 28 measured runners. Five of the six people it is tried on run steadily for eight seconds, 50 to 98 kg; the sixth, a man of 95 kg and fifty who has hardly
trained, cannot, and keeps the measured run. None of them can yet go 4.2 m/s this way, so faster running and sprinting are the measured averages, as before.
A game asks once for each person, `OwnWalk w=own_walk(b)`, about a second of work, and then `treads_of(path,face,step,b,which,w)` where it had `treads`. `own_walk_and_run(b)` has the run as well and takes about four seconds. Turning hard, stopping, going backwards or sideways,
the arms and the sway from side to side are as they were.

Turning, their arms are held out from the body and bent for as long as they are pushed to a side, or a hand would go into the thigh or the hip that comes up to meet it (by eye). Hopping sideways, the foot that follows
no longer lands past where the leading one has just left. In a weave and a T-test at three speeds, for a man and a woman, 142 places where a body went into itself or a foot slid are now none, before any rule puts a pose right.
Up on the ball of a planted foot, they turn on it, and the heel comes round after the hips. Before, the hips went on round over a foot that stayed as it was put down, and in the tightest turns the knees crossed. Over twenty-two drills
one thing is left that no body can do, from two.

Walking, the hips ride over a leg that is nearly straight, tip and sway to the side they stand on, and turn against the chest. Braking, they sit and the chest comes forward, where the whole body
used to tip back like a plank; and a foot goes down up to 43 cm to the outside of a tight corner. Somebody braking hard used to put down again, for a hundredth of a second or two, a foot that had just left
the ground; now it waits its turn. Thirty metres in 4.2 s asks for a best speed of about 9 m/s, and at that the Illinois run takes ours 16.05 s: the 113 players measured took 16.28, and the professionals among them 16.01.

Next, in this order: the run made by muscles pulling, and the walk's arms and sway; handball; then the swings of bat, racket, stick and club held to measurements.

## What nobody can do

`lib/possible.cap` watches anybody, moment by moment, in any sport, and says what could not have happened: a joint past where it stops, a
joint or a body turning faster than anybody's, somebody faster than they can run or stopping harder than the ground lets them, hanging in the
air, hips dropping faster than a fall, running in a crouch, feet under the ground or sliding while they stand on them, and a part of a body inside itself, somebody else or a thing. A match gives it
every player and everything they could hit, and reads the list. `looked_over` does the same for one movement.

The foot bends at the ball. `Stance.n[76]` and `n[77]` say how far the left and right toes are bent up, 64ths of a degree, `Rig.toes` is their frame, and `sole_of` gives the heel, the ball and the end of the toes. The jump is
the first move to use it: the heels come up over flat toes about a sixth of a second before the feet leave, the ball goes 40 ms before, and the toes last. Yamauchi and Koyama 2022 (PubMed, https://doi.org/10.1371/journal.pone.0268634)
found people jump lower with that joint held still; we found no published angle for it in a jump, so 48 degrees at the most is ours. Ankles went through 61 to 68 degrees in thirty-eight men's jumps (Dynamic loading and kinematics analysis of
vertical jump, 2016, PubMed, https://doi.org/10.1186/s40064-016-3682-3), and here through about 100: the shins still lean too far forward at the bottom of the dip.

`lib/limits.cap` is the rule nobody gets round, however somebody is placed: as a pose (`Athlete.enter`, `MovingPerson.at_pose`, `rigged_in`), as bones (`Athlete.placed`, `MovingPerson.at_rig`, `lively`; `bones_put_right` mends the rig itself, so whoever holds it has the
bones as they are drawn) or sent to a page or a game (`moves_between`). So no body is drawn with a joint past where it stops or an arm or leg through its owner. There is one way round it, and it has to be asked for in those words:
`limits.draw_even_what_no_body_can_do(because)`, after which `limits.says()` says so. A whole recording, 81 columns a line, goes through `lib/recording.cap` before it is handed on. The Dying Swan as it was written down on 26 December had a limb in its owner in
1,023 of 8,676 moments, 52 mm at the worst, and has none after it; nothing jumps, though her right forearm goes round the left at 490 degrees a second where the two went through each other, 161 to 163 s in. A pose that can be done is not touched. One that cannot becomes the nearest that can, and `limits.says()` counts them, so that whoever wrote the movement can mend it. Somebody who has stretched for years goes further: `body.limbered(1000)`, which `dancer_of` does by itself. A dancer's pointed foot is 89 degrees
(fifteen women, https://wlv.openrepository.com/items/b34e62b0-06b0-4ca1-b2ea-c6f32b4f6add, not read in full) and a professional's thigh turns out 30 to 80 (twenty dancers, https://www.artanim.ch/pdf/publications/7.pdf, not read in full), both found by the
ballet studio work; the rest of what is added for them is ours. 1,500 poses thrown together by dice, 720 of them with a joint
past its stop and 586 with a body inside itself, all came back right (`programs/limits_checks.cap`). Of the ten poses written by hand in `lib/plays.cap`, eight were already within it; the mark's foot moved 8 degrees and the bowler's
front forearm 31. What is held is put where the hands are after that: take them from `w.rig` or `a.where()`. What is between two bodies, or a body and a thing, is `research/keel-physics/lib/apart.cap`, and `yielding` takes its pushes.

The toe joint is in running, walking, shuffling, turning and getting up as well as in the jump: toes lie flat as the heel rises, to 46 degrees, then the foot goes onto their ends, and they are drawn up before a heel lands. The ankle gives by what the toes took, so
walkers lift the heel earlier and runners leave the ground steeper. In sideways changes the hips no longer drop by 120 mm in 10 ms, a first step no longer crouches, and a foot just put down is no longer cut short.

`lib/doable.cap` goes one better: it takes how a game asks somebody to stand, moment by moment, and gives back the nearest thing a body can
do. Joints stop where they stop, arms and legs go round the body and not through it, what is too fast is spread over the moments beside it, and
a foot that is stood on stays where it is. The moment a ball is met is left alone. What it gives is sealed, so a game that draws only that cannot
draw what nobody can do.

Both were run over every move in this list. Walking, running any way, the jump shot and the netball shot were clean as written. The other
sports moves had 61 faults between them as written, and 12 after `lib/doable.cap`; now 2 and none (the serve's racket turns over too fast behind the back; the other shows only on the woman `doable_checks` uses). A leap or a kick now hangs from its weight: with the arms and trunk as the sport writes them, the middle of the body falls freely off the ground, and nothing pulls it down faster than that with a foot planted (`armed` in `lib/gait.cap`). The hips come out of a landing at the speed they fell, and over a braced leg as if thrown. The golf drive, hockey hit, baseball swing, cover
drive, forehand, throw and spin pass ask for nothing a body cannot do. What is left as written: the legs of the drop punt and the shot at goal touch as the kick is
drawn back, the spike falls too fast, and the bowler and the marker drop hard on to the front foot.

A swing that is written pose by pose used to let its feet follow from the poses, so both slid, by up to 20 cm. It can now say where each foot is
(`Movement.stand` and `swing`, `lib/moves.cap`): the hips go where the poses would have them over those feet, and the legs reach from there. A foot may roll
on its toes or open on its heel, and nothing else. With both feet up, the body flies as a thrown thing does. The paths of the hands in these swings were found by trying a few hundred small
changes to each and keeping what took the arms out of the body and the joints back within their range, with the moment of the hit held nearly where it was.
Where the feet go in the swings is by eye, but for the golfer's and the batter's width of stance, which `holding/` checks.

## Where the figures come from

Found through PubMed unless it says otherwise, and read in full unless marked.

| What | Taken from |
|---|---|
| Running at 3.5, 5.2, 7.0 and 9.0 m/s: 1.31, 1.47, 1.75 and 2.18 strides a second; each foot down 0.243, 0.188, 0.145 and 0.118 s; which muscles pull, and how hard | [Dorn 2012](https://doi.org/10.1242/jeb.064527), nine runners. A [correction](https://doi.org/10.1242/jeb.075051) to it was published, which we have not read |
| Running at 2.5, 3.5 and 4.5 m/s: strides, how far apart the feet land, and the angles of hip, knee and ankle | [Fukuchi 2017](https://doi.org/10.7717/peerj.3298), 28 runners |
| Elite sprinters: men 10.6 m/s with each foot down 0.090 s, women 9.6 m/s and 0.095 s | [Murphy 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8580521), 38 sprinters |
| Thigh 34 degrees back to 64 forward at top speed in team players; how far in front the foot lands | [Clark 2025](https://doi.org/10.3389/fspor.2025.1535798), found on the web |
| How far somebody travels while a foot is down hardly changes with speed: about 0.97 m | [Clark 2020](https://doi.org/10.1242/bio.053546), 40 people |
| The first three steps from a standing start: 4.5 to 4.7 a second and 0.98, 1.12 and 1.27 m long; each foot down 0.18, 0.16 and 0.15 s, with 0.04 to 0.06 s in the air; trunk 49, 44 and 41 degrees off upright as the foot leaves | [Standing and Maulder 2017](https://pmc.ncbi.nlm.nih.gov/articles/PMC5358026/), ten men who play team sports, found through PubMed |
| The first 5 m and the next 5: each foot down 0.148 and 0.126 s, 0.096 and 0.125 s in the air | [Lockie 2015](https://doi.org/10.1515/hukin-2015-0109), 28 men |
| The first three steps of quicker and slower starters | [Murphy, Lockie and Coutts 2003](https://pmc.ncbi.nlm.nih.gov/articles/PMC3963247/) |
| Stopping from 7.05 m/s: 1.97 s, 6.87 m, about seven steps; the first braking knee bends to 93 degrees | [Lin 2025](https://doi.org/10.1002/ejsc.70014), 32 men |
| Turning through 90 degrees: 4.6 m/s in, 3.3 out; the last foot down 0.31 s and planted 0.31 m to the side; the trunk tips 15 to 27 degrees; the knee of the last foot 23 degrees as it lands and 62.5 (spread 7.2) at most | [Dos'Santos 2021](https://doi.org/10.1007/s40279-021-01448-3), 61 men |
| The knee bends more in the step before a turn than in the turn itself, at 90 degrees and at 180 | Jones and others 2016 (not read), as [a review](https://e-space.mmu.ac.uk/626016/3/The%20role%20of%20the%20PFC%20-%20R2.pdf) reports it, found on the web |
| Before a sidestep they knew was coming, footballers put the foot of the step before across the middle of the body | [Byrne 2022](https://doi.org/10.1111/sms.14194) (not read in full), 60 men who play Australian football, found through PubMed. How far across, 70 thousandths of height, is by eye |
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
| Overarm throw: stride 52% of height, ball 21.6 m/s, hips turning at 432 and chest at 646 degrees a second | [Owens 2024](https://doi.org/10.1177/23259671241288889), 36 overhead throwers, found on the web |
| As the front foot lands: elbow bent 95 degrees, upper arm lifted 85 and laid back 30 to 45; laid back 159 to 168 at most; elbow 32 as the ball leaves and the trunk 24 to 34 aside | [Manzi 2023](https://doi.org/10.1177/23259671221147874), 418 baseball pitchers, found on the web |
| Front knee from 45 to 30 degrees; trunk 35 forward and 20 aside as the ball leaves | [Diffendaffer 2023](https://doi.org/10.1177/19417381221078537), a review, found on the web |
| When each part of a throw comes | [Boland 2023](https://doi.org/10.26603/001c.75224), young pitchers, found on the web |
| Jump shot: knee 110 and hip 136 degrees open at the deepest, elbow 60; let go at 1.39 of height; heels 21 to 30 cm up | [Cabarkapa 2021](https://doi.org/10.3390/sports10010002), 13 good shooters, found on the web |
| Jump shot: knee opening at 743 and elbow at 1658 degrees a second; 0.58 s in all | [Li 2025](https://doi.org/10.7717/peerj.19983), 12 players, found on the web |
| Spike: 3.75 m/s in; last two steps 1.52 and 0.24 m; knees 90 and 116 degrees open; trunk 38 forward, arms 87 back; hips up 0.64 m; knees opening at 884 and 757 degrees a second | [Fuchs 2019](https://doi.org/10.1080/02640414.2019.1639437), 15 elite men, found on the web |
| Spike: upper arm lifted 130 to 133 degrees and laid back 160 to 163, elbow bent 34; ball 15.7 m/s | [Reeser 2010](https://doi.org/10.1177/1941738110374624), 14 women, found on the web |
| Jump serve: the hand at 15.7 m/s | [Liu 2025](https://doi.org/10.1186/s13102-025-01421-x), found on the web |
| Spin pass at a run: the head at 88% of standing height as an 8 m pass is let go | Worsfold and Page 2014, Int J Performance Analysis in Sport 14(1), 296 to 306, 30 players, found on the web |
| Spin pass from the ground: ball 12.3 m/s, elbows opening at 199 and 317 degrees a second | [Sayers and Ballon 2017](https://core.ac.uk/download/235627574.pdf), 13 players, conference paper, found on the web |
| Shuffling: the trailing foot lands, then the leading one before the trailing one has left, and then both are off the ground; seen from 1.0 to 3.0 m/s | [Yamashita 2017](https://doi.org/10.1016/j.jbiomech.2017.03.027) (not read in full), seven men, found through PubMed |
| Shuffling at 3 m/s: the leading foot pushes up with 1.91 times their weight and the trailing one with 2.19 | [Kuntze 2009](https://pmc.ncbi.nlm.nih.gov/articles/PMC3737798), nine badminton players, found on the web |
| Running backwards at 3.2 to 5.4 m/s: 92 to 128 strides a minute, a foot down 30 to 37 percent of a stride; toes 22 to 29 percent of a leg behind the hips as they land and 42 to 48 in front as they leave; hips through 38 to 42 degrees, knees 76 to 87; hips rising and falling 31 to 65 mm | [Arata 1999](https://apps.dtic.mil/sti/pdfs/ADA366361.pdf), 30 men, a dissertation, read through an automatic summary |
| Walking backwards at 0.8 m/s: a stride 1.12 m, a foot down 61 percent of it, knee 30 degrees bent as it lands and 54 at most, hips through 39 | [Donno 2023](https://doi.org/10.3390/s23104671), 24 adults, found through PubMed |
| Changing direction in a shuffle at 2.1 m/s: the foot is down 0.36 s in men and 0.32 in women, a little under half of it slowing down | [Han 2026](https://doi.org/10.24985/kjss.2026.37.2.367), 22 adults, found on the web |
| The knee gives 64 to 66 degrees, each 7 to 10, on the leg they turn on | [Tang 2023](https://doi.org/10.37190/abb-02400-2024-02), 16 basketball players, found through PubMed |
| Professionals shuffle 5 m out and back in 2.67 to 2.87 s, which is 3.5 to 3.7 m/s with the turn in it | [Leidersdorf 2022](https://doi.org/10.3390/sports10110186), 140 players, found on the web |
| Walking at 1.01, 1.34 and 1.56 m/s: the hips tip 6.8, 8.5 and 9.5 degrees from side to side, and turn 10.1, 11.8 and 14.5 | [Buganè 2014](https://doi.org/10.1186/1475-925X-13-146), 16 adults, found through PubMed |
| Walking at 1.0 to 2.0 m/s: an arm swings 25 to 30 degrees and the elbow 14 to 17 | [Kim 2025](https://doi.org/10.3390/app15126593), 20 men, found on the web |
| Walking: knee about 20 degrees as the weight comes on, nearly straight half-way, 40 as the foot leaves and 60 in the air | a [review's table](https://pmc.ncbi.nlm.nih.gov/articles/PMC555760/), found on the web |
| Running at 3.58 m/s: hips tip 13.1 degrees in women and 8.9 in men, and the chest turns 34.5 and 22.6 | [Ford 2013](https://doi.org/10.1249/MSS.0b013e3182825aca) (not read in full), found through PubMed |
| Each metre a second faster turns the chest 3.4 degrees more and the hips about 4, and tips the trunk a degree further forward | [Preece 2016](https://doi.org/10.1016/j.gaitpost.2016.03.011) |
| The Illinois run: 16.28 s (spread 0.57), professionals 16.01, amateurs 16.30, students 16.54; 30 m in 4.23 s | [Kutlu 2012](https://doi.org/10.2478/v10078-012-0053-1), 113 men who play soccer, read through an automatic summary |
| How long the foot that turns somebody is down: 0.16 to 0.28 s at 45 degrees, shorter the faster; 0.25 to 0.31 at 90; 0.39 to 0.50 at 135; 0.42 to 0.52 right round | [Dos'Santos 2018](https://doi.org/10.1007/s40279-018-0968-3), a review; its table of a dozen studies |
| The T-test: 12.2 s for 34 women who play soccer as amateurs | Yilmaz and others 2017 (PMC5384069), as the soccer drills already cite it |
| Women's average for it, 18.0 to 21.7 s | [norms after Getchell 1979](https://topendsports.com/testing/tests/illinois.htm), a testing site |
| How the hip, knee and ankle go through a stride, by speed, sex, age and build, 0.5 to 1.75 m/s | According to PubMed, [Moissenet 2019](https://doi.org/10.1038/s41598-019-45397-4), 54 adults |
| How much each part of a body weighs and where it balances; what each joint pushes with in a walk, by eye from its figures | D. Winter, Biomechanics and Motor Control of Human Movement |
| Walking at 1.27 m/s, the shoulder goes 17 degrees forward and 8 back, and the elbow from straight to 27 degrees | According to PubMed, [Kahn 2019](https://doi.org/10.1186/s12984-019-0637-2), its 36 healthy adults |
| A body of seven parts moved by muscles alone, and a floor of springs under heel and toe: the kind of model, not its numbers | [Geyer and Herr 2010](https://pubmed.ncbi.nlm.nih.gov/20378480) (not read in full) |
| Standing up from face down as fast as they can: about 2 s to be upright and steady, women and men alike | [Sanchez 2023](https://doi.org/10.5937/nabepo28-47624) (not read in full), found on the web |
| Best speed backwards 0.7 of forwards; 7 percent of a footballer's purposeful movement backwards and 8 sideways | Weyand and others, as [a review](https://core.ac.uk/download/161882308.pdf) reports it, and [Bloomfield 2007](https://pmc.ncbi.nlm.nih.gov/articles/PMC3778701) (neither read by this thread; from the soccer library's notes) |
| How far each joint goes | round figures for grown people after the American Academy of Orthopaedic Surgeons, with room added by this thread |
| Knee opening at up to 1874 degrees a second, thigh forward at up to 745, ankle at 860, in kicks | [Kellis and Katis 2007](https://pmc.ncbi.nlm.nih.gov/articles/PMC3786235), a review of nine studies |
| The best serves: chest turning at 870 degrees a second, hips 440, elbow opening 1510, wrist 1950, shoulder turning 2420 in men and 1370 in women | [Fleisig 2003](https://research-repository.uwa.edu.au/en/publications/kinematics-used-by-word-class-tennis-players-to-produce-high-velo/), 20 players at an Olympics (not read in full) |
| A two-handed pass from the chest: shoulder 731, elbow 1265 and wrist 1531 degrees a second, ball at 11.8 m/s | According to PubMed, [Li 2021](https://doi.org/10.3390/ijerph18020700), 11 young basketball players |
| An arm drawn back to throw is turned out 144 degrees (SD 11): the shoulder 106, the shoulder blade tipping 24, the upper back 9 | According to PubMed, [Miyashita 2010](https://doi.org/10.1177/0363546509347542) (not read in full), 20 college baseball players |
| Getting up from the back: most often one arm pushes and the other reaches, the trunk comes forward and turns, and the legs go through a lopsided squat | According to PubMed, [King 1995](https://doi.org/10.1093/ptj/75.11.952) (not read in full), 39 young adults |
| A quarter of them keep both sides alike | According to PubMed, [VanSant 1988](https://doi.org/10.1093/ptj/68.2.185) (not read in full), 32 young adults |
| It takes young adults 3.7 s and older ones 5.7; people of 50 to 90, 4.1 (1.8 to 7.2) | According to PubMed, [Cattuzzo 2020](https://doi.org/10.3390/ijerph17165794), a review, from Schwickert 2015 and Bohannon 2004 |
| Between sprints people rest standing with the hands on the knees or behind the head, walking with them on the hips, or lying down; lying down slows the heart soonest and none of them helps the next sprint | According to PubMed, [Charry 2023](https://doi.org/10.23736/S0022-4707.23.15109-7) (not read in full), 16 young adults |
| Somebody moving is in balance when their weight, carried on by its speed over the square root of the ground's pull over its height, is over their feet | According to PubMed, [Hof 2005](https://doi.org/10.1016/j.jbiomech.2004.03.025) (not read in full) |

The most a joint may turn in `lib/possible.cap` is over all of these. A pitcher's shoulder turns several times faster than a server's; 8500 is this
thread's own ceiling for it, not a figure read in a paper, and so are the limits for the head, for bending aside and for stopping (11 m/s2).

**Not measured, and by eye:** how far a runner's elbows bend and arms swing; how much the chest turns against the hips when sprinting; the thigh and knee at speeds between the ones above; how the toes point in the air.
