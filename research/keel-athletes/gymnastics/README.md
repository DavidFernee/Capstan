# Keel gymnastics

Floor work and a vault, by the shared Keel people. A gymnast's joints are led by their muscles; everything else, how high
they go, how fast they turn, how they twist and how hard they come down, is worked out from Newton's laws.

Four skills so far, each done from its first touch of the ground to standing still, by one woman and one man, both grown and
both invented:

- a double back somersault, tucked, off the sprung floor;
- a straight back somersault with a full twist, off the sprung floor;
- a handspring vault;
- a handspring vault with a half twist.

![Each skill as a strip of moments, done by a plain wooden figure](images/four-skills.jpg)

![A woman in the middle of a full twist](images/woman-full-twist.jpg)

![A man just off the vaulting table](images/man-vault.jpg)

![A forward roll, a kick up to handstand, both from right to left, and a back handspring](images/drills.jpg)

![Cartwheels, hers above and his below, from left to right](images/cartwheels.jpg)

![A round-off, hers above and his below, from left to right](images/round-offs.jpg)

![A running step, a skip, a long step on to the left foot and a round-off, hers above and his below, from left to right](images/run-round-off.jpg)

![The same run and round-off with a tucked back somersault straight after it, hers above and his below](images/run-somersault.jpg)

![From right to left: a bridge pushed up from lying down, hers; a split slid down into, his; and a split jump, hers above his](images/limber.jpg)

![Round-offs that go straight on: hers into a double somersault, hers into a full twist, his into a double somersault](images/passes.jpg)

All but the cartwheels, the two with a run and the bridge, split and split jumps were drawn before the two of them had the shared people's newest bodies, and show the same moves by the bodies of
the day before.

They also train, as gymnasts do on an ordinary day: drop landings, jumps, forward rolls, handstands, a back handspring from
standing, cartwheels, jumps off the springboard, a round-off, a round-off out of a
run, the same with a somersault straight after it, a round-off that goes straight on into a somersault, bridges, splits and split
jumps. `lib/training.cap`, `lib/limber.cap` and the files beside them hold those drills and `programs/drill_checks.cap` measures them.

## What training showed

A somersault that goes wrong can go wrong in a dozen places. A drop off a box has only one: the landing. So the drills came
first, and each fault was mended where every skill uses it.

- **Landings were folded by a clock.** The plan bent the legs so many degrees in so many milliseconds, whatever they met. Off a
  box 0.8 m high the stiff feet hit at 25 times body weight after 6 ms, and then the legs folded so fast that the feet left the
  mat again. Now nobody's plan bends the legs once the feet are down: the pull of the muscles and the push of the mat do
  (`lib/pushing.cap`).
- **A muscle that is late makes balance rock.** Muscles take time to rouse. Standing still only worked once the nerve asked for
  more than was needed until the muscle got there.
- **The floor and mats were too stiff**, and set by hand. They now give as the sport's own drop tests require (below).
- **Legs that straighten by plan push harder than anybody can.** The first back handspring left the floor at 5 m/s from a sitting
  dip, far beyond the same woman's best jump. Take-offs in the drills are now muscle alone. The take-offs of the four skills
  are still planned, with a charge for asking a joint for more than it holds.
- **Only hands and feet used to meet the ground.** Knees, seat, back and head do now, or nobody could roll.
- **What looks like a roll may be a jump.** The first forward rolls passed every check, and only a slow strip of moments showed
  that both of them leapt over without the back ever touching. A roll now has to bring seat, loins, back and shoulder blades to
  the floor, and may not leave it for long. The same looking found a back handspring that bounced off the hands back to where it
  began.
- **Arms on the table were as stiff as the plan said.** Wrists, shoulders and hips now go after the plan only as far as their
  muscles take them, and a wrist stops where the shared body rules stop it.
- **A landing can pass every measurement and still be a fall.** All eight skills looked clean in the figures. Seen slowly, several
  went down on to the knees before standing up. Knees, seat and hands now have to stay 150 mm clear of the mat.
- **Hips have to fold forwards on landing.** The man came down nearly straight, his hips arched 27 degrees backwards and his knees
  dived at the mat. Searching on from there never mended it, because practice was not told what was wrong. Now it is, and a check
  asks it of every landing. It caught his plain vault too.
- **Suppleness was being lost.** The gymnasts are written as limber, but the shared training gave back a body with anybody's
  joints. `gymnasts_body` puts it right here until the shared mend arrives.
- **A back handspring has to be learnt in stages.** Tried whole it never came. First the sit, the throw of the arms and the
  take-off alone, then the hands, then the landing: each took minutes.
- **A hand that comes down hard needs the wrist's ligaments early.** They only held at the last degree, and the wrist went past it.
- **Practising one part alone finds what practising the whole does not.** Vaults that fell over after landing were mended by
  practising only the numbers of the landing.

- **A stiff arm is thrown off the floor.** At 5 m/s the first round-offs bounced off the hands at once. Coming in with the shoulders
  and elbows a little closed, and pushing them open, keeps the hands down longer. And some came in turned already, with both hands
  down together, which is half a handspring: a check now asks that they go in sideways.
- **A round-off is only as good as what follows it.** By itself it passed every check. With a somersault straight after it, two faults
  showed: the feet came down too far under them, so they skimmed off low and long, and they faced ten degrees off the way they were
  going, so they drifted sideways and fell on landing. Both round-offs were learnt again, and the checks now ask for it.
- **A tuck can start to twist by itself.** The little sideways spin a round-off leaves grew into half a twist in the woman's tuck. Holding
  one arm a little further out than the other stops it.

- **One hand or foot at a time needs its own give and its own balance.** The first cartwheels went over like a pogo stick: a straight arm
  took no shock, so the sprung floor threw each hand off again. Each knee and elbow now gives by itself under what it bears, and the
  ankle or the fingers of the one that stands press to keep the body from tipping. They also come up when they feel the first foot land,
  where before they came up at a set time and mostly fell.

- **A round-off that nobody ran into had been given too much.** The first ones began as the hand touched, at about 5 m/s, a speed practice had
  chosen. Run into from the right foot, with a skip and a long step on to the left (`lib/hurdle.cap`), the hand comes down at 3.8 to
  4.0 m/s and turned only about 50 degrees, and the round-off had to be learnt again to suit.
- **Turning the wrong way still nearly works.** To put the left hand down first they must turn to the right. Practice first found the other
  way, and every try drifted sideways. Our own measure of which way they faced was wrong for somebody upside down, so nothing had said so.
- **A run finds what a chosen start hides.** What a round-off leaves uneven, a few degrees off square or one side a little higher, becomes sideways
  drift as soon as the feet push off again: 0.42 m/s for her and 0.62 for him. A slight bend to one side during the push takes some of it back.
- **Check the measure before the movement.** The checks said both came out of the round-off nearly square. They judged by the chest, which says
  little about somebody bent forward. By the line of the hips he was 10 degrees off and she 14. Practised again with that measure they are
  3 and 5 off, and the drift in the air fell to 0.28 m/s for him and 0.31 for her.
- **Elbows held straight jolt the second hand.** They now give a little all the way through.
- **A split is slid down into with the hands on the floor.** From standing, both fell over sideways half way. From one knee with a hand each
  side, as it is taught, both come down straight.
- **Look at the crouch, not only the jump.** The first split jumps opened wide and landed, and a slow look showed him crouching on the tips of
  his toes and her throwing her chest back. Both had begun on their toes. Standing flat first, heels down, and pushing with the hips well before
  the knees, both leave the floor upright, and he goes up at 2.95 m/s where it was 2.20. The jump with the hands by the head began on the
  toes too. Mended the same way, he rises 0.61 m where it was 0.39.
- **A joint may be able to go further than a skill was practised with.** The bodies are supple enough for a bridge and a split, but the flight
  code stopped every hip and back sooner. Letting them go further everywhere spoilt his handstand and his double somersault, so only the
  slow drills and the split jump use it (`stretches` in `lib/aloft.cap`).
- **A picture found what the figures passed.** The bridge and the split passed every check, and drawn with real people both began in the air
  and dropped on to the floor. A check now asks how far they drop as they begin.

## How it works

`lib/aloft.cap` is the whole of the physics. A gymnast is sixteen solid parts on the shared body's bones. A plan
(`lib/shapes.cap`) says what the joints do and when. Where the body goes and which way up it is are never written down:

- **In the air** the middle of the body falls at 9.81 m/s², and the spin it left the ground with does not change, to the last
  figure. How fast the body turns follows from its shape, so a tuck turns faster and a stretch slower. Dropping one arm and
  raising the other tilts the body, and a tilted somersaulting body twists. Nothing in the code says "twist".
- **On something**, a hand, foot, knee, seat, back or head is pushed back by a spring and a damper, and grips. That push changes
  speed and spin alike.
- **Landing, jumping and standing on hands** are done by muscle (`lib/pushing.cap`). Ankles, knees and hips, or wrists, shoulders and
  hips, speed up by what the muscles pull, what the ground pushes, and what the rest of the body does to them. A muscle pulls
  less the faster it shortens, half as much again while it is drawn out, and takes time to rouse and to let go. Balance is kept by
  where under the foot or hand the push goes, never by a hand from outside.
- **Nobody is stronger than they are.** Each ankle, knee, hip and shoulder holds what the muscle on that person holds
  (`lib/gymnast.cap`). Asked for more, the joint gives, and a landing that is too hard folds them. The limits are sealed: two
  programs in `refused/` try to write a stronger body, and the compiler refuses both. No joint goes faster than
  `quickest_joint`, or past where it stops.

The run-up of a vault is not faster than that person's own top speed (`../training`).

### Practice

A skill is about thirty numbers: when to open the shoulders, how far to fold, when to drop the arm. `lib/practice.cap` finds
them as a gymnast would, by trying the whole skill a little differently and keeping what goes better. **The numbers in
`lib/learnt.cap` were found by a stronger search outside Capstan** (covariance matrix adaptation, a throwaway Python script that
only ran the Capstan program and read its score). It is not in the repository and nothing here needs it. The numbers belong to
those two bodies: somebody longer or lighter has to practise for themselves.

What practice aims at: the number of turns and twists; standing still at the end, with the feet a little ahead of the body as
they touch; the time on the floor and the speed upwards off it; for the vault, the push off the board, and when and at what lean
the hands meet the table and leave it. **Agreement on those is no evidence that the physics is right.** What was not aimed at is
marked "came out" in the checks.

## Beside real gymnasts

Speeds in m/s, heights in m. "Aimed at" means practice was told to look for something near it.

| | Woman | Man | Measured of real gymnasts |
|---|---|---|---|
| **Double back somersault, tucked** | | | |
| on the floor before it, ms (aimed at) | 87 | 93 | 112 to 130 |
| up off it (aimed at) | 4.45 | 4.00 | women 3.54 ± 0.85 and 4.4 ± 0.3, men 4.20 ± 0.46 |
| still going back | 1.73 | 2.96 | women 1.7 and 2.30, men 3.21 |
| body's middle at its highest | 1.99 | 1.91 | women 1.95 ± 0.22, men 2.16 ± 0.15 |
| **Straight back with a full twist** | | | (no measured full twist was found) |
| on the floor before it, ms (aimed at) | 84 | 99 | 112 for a straight double |
| up off it (aimed at) | 3.97 | 3.69 | |
| **Handspring vault** | | | |
| run-up | 7.69 | 7.88 | women 7.63 ± 0.32, men 8.45 ± 0.28 |
| off the board: up, along (aimed at) | 4.16, 4.17 | 4.17, 4.08 | 3.67 to 4.02, 4.53 to 4.93 |
| in the air to the table, ms (aimed at) | 228 | 190 | 150 |
| lean as the hands touch, degrees (aimed at) | 41 | 30 | 33 to 40 |
| on the table, ms (aimed at) | 135 | 128 | 130 to 250 |
| off the table: up, along (aimed at) | 2.75, 3.75 | 3.35, 2.79 | 2.86 to 3.54, 3.12 to 3.62 |
| lean as the hands leave, degrees (aimed at) | 86 | 75 | 77 to 79 |
| body's middle at its highest (woman's aimed at) | 2.66 | 2.88 | women 2.41 ± 0.15, men 2.87 ± 0.16 |
| lands past the table (woman's aimed at) | 2.55 | 1.68 | women 1.84 ± 0.30, men 2.53 ± 0.32 |
| **Back handspring from standing** | | | |
| leaves the floor: along, up (aimed at) | 1.72, 1.89 | 1.34, 1.27 | 1.76 ± 0.32, 0.88 ± 0.23 |
| in the air before the hands, ms | 302 | 202 | 220 ± 20 |
| on the hands, ms | 116 | 173 | 320 ± 40 |
| in the air after them, ms (aimed at) | 377 | 332 | 140 ± 20 |
| **Drop landing from 0.8 m** | | | |
| the most the mat pushes, body weights | 8.0 | 9.1 | girls 7.17 ± 0.42 |
| the knees bend to, degrees | 100 | 115 | girls 83 ± 14 |
| **Round-off, from the first hand down** | | | |
| on the hands, ms | 109 | 122 | |
| first hand to feet, ms | 267 | 333 | 300 ± 30, on to a vaulting board |
| the most on the second hand alone, body weights (aimed at) | 2.30 | 2.11 | women 1.48 to 2.38 |
| goes back at (aimed at) | 4.29 | 4.30 | women 4.30, men 4.32 |
| comes down at (aimed at) | 1.67 | 1.48 | women 1.50, men 1.20 |
| **Run, skip and long step into a round-off** | | | |
| goes along as it begins | 4.47 | 4.72 | |
| still goes along as the first hand comes down (aimed at) | 4.10 | 4.15 | five women on the floor 3.3 to 3.7, five elite women going on to a board 4.81 to 5.31 |
| in the air in the skip, ms (aimed at) | 137 | 186 | |
| on the hands, ms | 108 | 76 | |
| first hand to feet, ms (aimed at) | 332 | 303 | 300 ± 30, on to a vaulting board |
| the most on the second hand alone, body weights (aimed at) | 2.39 | 2.32 | women 1.48 to 2.38 |
| goes back at (aimed at) | 3.56 | 3.88 | women 4.30, men 4.32 |
| comes down at (aimed at) | 1.47 | 1.40 | women 1.50, men 1.20 |
| **Run, round-off and straight on: single back somersault, tucked** | | | (none was found) |
| on the floor between them, ms (aimed at) | 77 | 96 | 112 to 130, before double ones |
| up off it (aimed at) | 3.24 | 2.16 | |
| still going back | 1.83 | 3.25 | |
| **Round-off and straight on: double back somersault** | | | |
| on the floor between them, ms (aimed at) | 89 | 100 | 112 to 130 |
| up off it (aimed at) | 4.01 | 3.51 | as above |
| still going back (aimed at) | 1.98 | 1.51 | as above |
| **Round-off and straight on: full twist** | | not learnt yet | |
| on the floor between them, ms (aimed at) | 99 | | |
| up off it (aimed at) | 4.43 | | |
| **Cartwheel, from the first hand down** | | | (no measured grown gymnast was found) |
| second hand, ms | 237 | 283 | |
| first foot, ms | 706 | 645 | |
| second foot, ms | 1259 | 1295 | |
| **Jump off the springboard**, up off it (aimed at) | 3.53 | 4.73 | |
| **Bridge**, hips up at | 0.65 | 0.73 | (nothing measured was looked for) |
| shoulders short of being right over the hands (aimed at) | 0.24 | 0.24 | |
| **Split**, thighs apart, degrees (aimed at) | 178 | 178 | |
| **Split jump**, thighs apart, degrees (aimed at) | 176 | 174 | |
| up off the floor (aimed at) | 2.00 | 2.95 | |
| **Jump from standing, hands by the head** (aimed at) | 0.29 | 0.61 | men of national teams 0.61 ± 0.05 |

The measured vaults are of several kinds, most of them harder than a plain handspring, and the measured gymnasts are among the
best in the world. The most the ground pushes at a landing here is 10 to 17 times body weight, and 21 in the woman's plain vault;
a single back somersault was measured at 12.5.

Turns, landings and joints of all eight are in `programs/skill_checks.cap`.

## What is wrong or missing

- **All the somersaults are landed deeper than real gymnasts land them.** Knees bend to about 135 degrees, and stay 170 to 280 mm
  clear of the mat. Bracing the legs harder beforehand did not help: they then bounced over.
- **Ten checks fail, all by a little except his cartwheel's, and are left failing.** The man's full twist leaves the floor at 3.69 m/s where 3.70 is asked,
  and his knees come to 146 mm off the mat where 150 is. She finishes her cartwheel turned about 30 degrees from square to the line. His second
  foot comes down 50 ms late in his, and he takes a small step at the end, with a foot off the floor for 270 ms where 60 is allowed. In the
  round-off out of a run the floor pushes her with 9.9 times her weight where 9.0 is allowed, and she goes back at 3.56 m/s where 3.70 is asked;
  his second hand comes down 35 ms after the first where 50 is asked, and he is on his hands for 76 ms where 100 is. In the somersault after it
  he goes up at 2.16 m/s where 2.30 is asked.
- **The round-offs and somersaults out of a run are not sure yet.** With every number changed by about one part in a hundred, most tries fail.
- **The man's landings are delicate.** A small change to one of his numbers can make him fall, so he is not yet a gymnast who could
  land on a bad day.
- **The jump with the hands by the head is high enough and not tidy.** He drifts forwards at 0.6 m/s where he should go straight up, and in the
  air the shins of both fold up behind them.
- **The hands leave the floor too soon in the back handspring**, after 116 and 173 ms where 320 was measured, so the flight after
  them is far too long. The woman also leaves the floor too steeply.
- The woman's plain vault goes too high and too far, and lands at 21 times body weight, which is too hard.
- **A full twist off the vault did not come.** The best tried went four fifths of the way round and fell, so the
  vault has a half twist.
- **The man cannot yet do a round-off into a full twist.** He turns and twists the right amount and comes down on his feet, then goes
  over backwards. The checks say "not learnt yet" for it and check nothing else about it.
- In the passes they still drift sideways at 0.30 to 0.44 m/s in the air, which the landing has to take up.
- **Only a single somersault comes out of the run so far.** It is low, and he hops and rocks before he stands still. The double and the full twist still
  begin as the first hand comes down, at about 5 m/s, a speed and turn that practice chose and faster than the run gives them.
- The run is one running step long: it begins as the right foot comes down, at a speed practice chose.
  In a round-off arms follow a plan and give at the shoulder and elbow. The four skills by themselves still begin as the feet touch out of a round-off, with the speeds measured of real
  gymnasts there; only the passes begin from their own round-off. The vault begins at the board.
- Left and right do the same on the ground, so nobody twists while still on the floor, as many real gymnasts do.
- Take-offs are shorter than measured, 84 to 100 ms on the floor against 112 to 130.
- Landings are stuck more often than in real life, because practice was told to stick them.
- A double somersault's landing can ask a joint for two or three times what it holds; it gives, as it should, but real
  gymnasts prepare better.
- **Nothing measured stands behind the cartwheel.** No timing of a grown gymnast's cartwheel was found, so the checks ask only for what makes
  it one.
- The vault's run-up is not trained yet, nor leaps out of a run; the split jump goes up from standing.
- **Their shoulders stay 0.2 m short of being over the hands in the bridge**, where a very supple gymnast brings them right over. The angles asked of bridges
  and splits are what gymnasts are commonly asked for; no source was read for them.
- Every skill is drawn with a different face, but only one woman and one man have practised, so the build is theirs: he is 1.69 m, 65.8 kg
  and 10.3% fat, beside 1.68 m, 66.0 kg and 9.7% measured; she is 1.57 m, 50.3 kg and 13.7% fat, and how her muscle is spread is an estimate.
- She wears a plain one-piece suit to a hand's breadth down the thigh and he a singlet and shorts, all without a design. Both suit and
  bare feet are the swimmers' (`../swimming`).
- The hall is a plain floor, board, table and mats, out of doors. Bars, beam, rings and pommel horse are not built.

## What is chosen

Nobody we could read had measured these, so they were set by hand and are not evidence of anything:

- how stiff and how damped the board and the runway are (`lib/hall.cap`). The floor, the landing mats and the table are set so that
  the weight dropped on them in the federation's own test sinks and springs back as it must: on the floor 69 mm and 290 mm, where
  the rule is at most 75 mm and 245 to 335 mm;
- how fast a muscle rouses, 35 ms, and lets go, 50 ms; what the weaker muscles of a joint can do beside the strong ones; how hard the
  fingers press the floor in a handstand, 32 newton metres each hand; and no time is allowed for a nerve to notice anything;
- how far each muscle pulls from its joint, and how long its fibres are, round figures for grown people (`lib/gymnast.cap`);
- how strong an elbow is, three tenths of what the shoulder holds, and how much slower than a spring a knee or an elbow that has given
  comes straight again;
- how fast an overloaded joint gives (`YIELDS_`), and how quickly somebody stands up from a landing;
- how early the wrist's ligaments take hold of a hand that comes down hard, 3 degrees before the end;
- how the ground gives along itself, a quarter as much as downwards, and how well it grips.

## Files

| File | Holds |
|---|---|
| `lib/parts.cap` | the body as solid parts: weight, middle and resistance to turning |
| `lib/shapes.cap` | shapes by joint angle, and plans of them in time |
| `lib/aloft.cap` | flight, spin, twist, contact, landing, balance |
| `lib/hall.cap` | floor, board, table, mats |
| `lib/gymnast.cap` | the gymnasts, and what their joints can hold |
| `lib/routine.cap`, `tumbling.cap`, `vaulting.cap` | the skills |
| `lib/pushing.cap` | legs and arms that stand on something by the pull of their muscles |
| `lib/training.cap` | drop landings, jumps, rolls, handstands, back handsprings, and what these two learnt |
| `lib/limber.cap` | bridges, splits and split jumps |
| `lib/hurdle.cap` | the running step, skip and long step before a round-off |
| `lib/rounding.cap` | round-offs, out of a run or not, and going straight on from one |
| `lib/judging.cap` | how far from well done anything was, for practice and the checks |
| `lib/skills.cap`, `learnt.cap`, `practice.cap` | the four skills by name, what these two learnt, and practising |
| `lib/cartwheel.cap`, `boarding.cap`, `basics.cap` | cartwheels, jumps off the springboard, and what these two learnt of them |
| `lib/no_turf.cap` | stands in for the shared grass, which no gymnast needs |
| `lib/drawn.cap`, `figure.cap` | the shared people dressed for it; a plain wooden figure for looking at movement |

`check.sh` builds everything with the native compiler and runs every check. `programs/strip.cap` draws a skill as a strip of
moments with the wooden figure, and `programs/gymnasts.cap` draws a dressed person, which takes about eight minutes for one small picture.

A diver or anybody else in the air can use `lib/aloft.cap` as it is: `going(body,plan,pads)`, `set_off`, `step`, `rig`.

## Sources

Read in full from PubMed Central:

- drop landings of girl gymnasts from 0.8 m on two mats, [doi 10.1038/s41598-025-26522-y](https://doi.org/10.1038/s41598-025-26522-y);
- Schärer 2019, run-up speeds, heights and lengths of vaults at the 2016 European Championships, [doi 10.1371/journal.pone.0213310](https://doi.org/10.1371/journal.pone.0213310).

Read through an automatic summary of the paper's page and not the text itself, so check a figure against the paper before using it
again. Conference papers of the International Society of Biomechanics in Sports:

- men's and women's double back take-offs, 1994 World Championships, [2934](https://ojs.ub.uni-konstanz.de/cpa/article/view/2934);
- women's double backs, Atlanta, [1618](https://ojs.ub.uni-konstanz.de/cpa/article/view/1618);
- landing of double backs, ten men, [2936](https://ojs.ub.uni-konstanz.de/cpa/article/view/2936);
- handspring with one and a half somersaults, Cheetham 1982, [894](https://ojs.ub.uni-konstanz.de/cpa/article/view/894);
- handspring with a full twist, five men, [5360](https://ojs.ub.uni-konstanz.de/cpa/article/view/5360);
- standing back handspring, eight gymnasts, [3237](https://ojs.ub.uni-konstanz.de/cpa/article/view/3237);
- the round-off on to a vaulting board, five elite women, [3917](https://ojs.ub.uni-konstanz.de/cpa/article/view/3917);
- the second hand in a round-off, five women, [5539](https://ojs.ub.uni-konstanz.de/cpa/article/view/5539).

And round-offs on to a vaulting board, 22 women, [Park and Kim 2017](https://koreascience.kr/article/JAKO201715147251871.pdf);
[men's national team jumps, PMC12434408](https://pmc.ncbi.nlm.nih.gov/articles/PMC12434408), read the same way.

Not read in full, only the abstract or an account of it:

- the trailing hand in round-offs, ten women, Seeley and Bressel 2005, [PMC3880892](https://pmc.ncbi.nlm.nih.gov/articles/PMC3880892);
- wrists and shoulders in a handstand, Kerwin and Trewartha 2001, [doi 10.1097/00005768-200107000-00016](https://doi.org/10.1097/00005768-200107000-00016);
- landing of a single back somersault, Wu 2019, [doi 10.7717/peerj.7914](https://doi.org/10.7717/peerj.7914);
- handspring double somersault vault, Hiley 2015, [doi 10.1016/j.humov.2015.05.006](https://doi.org/10.1016/j.humov.2015.05.006);
- twisting somersaults, Yeadon 1993, [doi 10.1080/02640419308729987](https://doi.org/10.1080/02640419308729987);
- weights and inertias of body segments, de Leva 1996, [doi 10.1016/0021-9290(95)00178-6](https://doi.org/10.1016/0021-9290%2895%2900178-6);
- time on the table, 0.16 to 0.25 s, from a thesis by Jackson, [core.ac.uk](https://core.ac.uk/download/288391044.pdf).

Sizes of the apparatus and its drop tests: International Gymnastics Federation, Apparatus Norms, March 2021, the tests through an
automatic summary. Sizes of grown gymnasts:
[PMC5548172](https://pmc.ncbi.nlm.nih.gov/articles/PMC5548172) (women), [PMC6363183](https://pmc.ncbi.nlm.nih.gov/articles/PMC6363183) (men).

The gymnasts are invented. No film was copied, and no real gymnast, club or sponsor is in it.
