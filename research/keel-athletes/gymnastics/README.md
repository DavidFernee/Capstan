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

## How it works

`lib/aloft.cap` is the whole of the physics. A gymnast is sixteen solid parts on the shared body's bones. A plan
(`lib/shapes.cap`) says what the joints do and when. Where the body goes and which way up it is are never written down:

- **In the air** the middle of the body falls at 9.81 m/s², and the spin it left the ground with does not change, to the last
  figure. How fast the body turns follows from its shape, so a tuck turns faster and a stretch slower. Dropping one arm and
  raising the other tilts the body, and a tilted somersaulting body twists. Nothing in the code says "twist".
- **On something**, a hand or foot is pushed back by a spring and a damper, and grips. That push changes speed and spin alike.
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
| on the floor before it, ms (aimed at) | 80 | 89 | 112 to 130 |
| up off it (aimed at) | 3.90 | 3.92 | women 3.54 ± 0.85 and 4.4 ± 0.3, men 4.20 ± 0.46 |
| still going back | 1.70 | 2.88 | women 1.7 and 2.30, men 3.21 |
| body's middle at its highest | 1.74 | 1.88 | women 1.95 ± 0.22, men 2.16 ± 0.15 |
| **Straight back with a full twist** | | | (no measured full twist was found) |
| on the floor before it, ms (aimed at) | 89 | 99 | 112 for a straight double |
| up off it (aimed at) | 3.79 | 4.00 | |
| **Handspring vault** | | | |
| run-up | 7.92 | 7.57 | women 7.63 ± 0.32, men 8.45 ± 0.28 |
| off the board: up, along (aimed at) | 3.69, 4.60 | 3.90, 4.25 | 3.67 to 4.02, 4.53 to 4.93 |
| in the air to the table, ms (aimed at) | 193 | 208 | 150 |
| lean as the hands touch, degrees (aimed at) | 32 | 33 | 33 to 40 |
| on the table, ms (aimed at) | 119 | 115 | 130 to 250 |
| off the table: up, along (aimed at) | 3.13, 2.91 | 2.91, 2.91 | 2.86 to 3.54, 3.12 to 3.62 |
| body's middle at its highest | 2.51 | 2.62 | women 2.41 ± 0.15, men 2.87 ± 0.16 |
| lands past the table | 1.68 | 1.80 | women 1.84 ± 0.30, men 2.53 ± 0.32 |

The measured vaults are of several kinds, most of them harder than a plain handspring, and the measured gymnasts are among the
best in the world. The most the ground pushes at a landing here is 17 to 30 times body weight; a single back somersault was
measured at 12.5. **That is too hard**, and the feet and mats here are probably too stiff.

Turns, landings and joints of all eight are in `programs/skill_checks.cap`.

## What is wrong or missing

- **The body leaves the table too soon**: leaning at 53 to 60 degrees, where real gymnasts have been measured at 77 to 79. So the
  vaults push off lower and longer than they should.
- **A full twist off the vault did not come.** The best tried went four fifths of the way round and fell, so the
  vault has a half twist.
- The round-off and the run before a somersault are not built. Each floor skill begins as the feet touch out of a round-off, with
  the speeds measured of real gymnasts there. The vault begins at the board.
- Left and right do the same on the ground, so nobody twists while still on the floor, as many real gymnasts do.
- Take-offs are shorter than measured, 80 to 99 ms on the floor against 112 to 130, and the men do not go as high as they should.
- Landings push too hard, as said above, and are stuck more often than in real life, because practice was told to
  stick them.
- A double somersault's landing can ask a joint for two or three times what it holds; it gives, as it should, but real
  gymnasts prepare better.
- Splits, bridges, leaps and beam work need more range than the shared joints allow. That should come with training, on the
  shared people, and has been asked for there.
- She wears a plain one-piece suit to a hand's breadth down the thigh and he a singlet and shorts, all without a design. Both suit and
  bare feet are the swimmers' (`../swimming`).
- The man's double somersault is landed so deep that he is nearly kneeling. Only hands and feet are pushed back by the ground, so a
  knee that reached it would go into it.
- The hall is a plain floor, board, table and mats, out of doors. Bars, beam, rings and pommel horse are not built.

## What is chosen

Nobody we could read had measured these, so they were set by hand and are not evidence of anything:

- how stiff and how damped the floor, board, table and mats are (`lib/hall.cap`); real equipment is tested by dropping a weight on
  it, which gives no single stiffness. The floor's was set so that the time on it before a somersault came near the measured;
- how far each muscle pulls from its joint, and how long its fibres are, round figures for grown people (`lib/gymnast.cap`);
- how fast an overloaded joint gives (`YIELDS_`), and how quickly somebody stands up from a landing;
- how the ground gives along itself, a quarter as much as downwards, and how well it grips.

## Files

| File | Holds |
|---|---|
| `lib/parts.cap` | the body as solid parts: weight, middle and resistance to turning |
| `lib/shapes.cap` | shapes by joint angle, and plans of them in time |
| `lib/aloft.cap` | flight, spin, twist, contact, landing, balance |
| `lib/hall.cap` | floor, board, table, mats |
| `lib/gymnast.cap` | the gymnasts, and what their joints can hold |
| `lib/routine.cap`, `tumbling.cap`, `vaulting.cap` | the skills, and what counts as going wrong |
| `lib/practice.cap`, `learnt.cap` | practising, and what these two learnt |
| `lib/drawn.cap`, `figure.cap` | the shared people dressed for it; a plain wooden figure for looking at movement |

`check.sh` builds everything with the native compiler and runs every check. `programs/strip.cap` draws a skill as a strip of
moments with the wooden figure, and `programs/gymnasts.cap` draws a dressed person, which takes about eight minutes for one small picture.

A diver or anybody else in the air can use `lib/aloft.cap` as it is: `going(body,plan,pads)`, `set_off`, `step`, `rig`.

## Sources

Read in full from PubMed Central:

- Schärer 2019, run-up speeds, heights and lengths of vaults at the 2016 European Championships, [doi 10.1371/journal.pone.0213310](https://doi.org/10.1371/journal.pone.0213310).

Read through an automatic summary of the paper's page and not the text itself, so check a figure against the paper before using it
again. Conference papers of the International Society of Biomechanics in Sports:

- men's and women's double back take-offs, 1994 World Championships, [2934](https://ojs.ub.uni-konstanz.de/cpa/article/view/2934);
- women's double backs, Atlanta, [1618](https://ojs.ub.uni-konstanz.de/cpa/article/view/1618);
- landing of double backs, ten men, [2936](https://ojs.ub.uni-konstanz.de/cpa/article/view/2936);
- handspring with one and a half somersaults, Cheetham 1982, [894](https://ojs.ub.uni-konstanz.de/cpa/article/view/894);
- handspring with a full twist, five men, [5360](https://ojs.ub.uni-konstanz.de/cpa/article/view/5360).

Not read in full, only the abstract or an account of it:

- landing of a single back somersault, Wu 2019, [doi 10.7717/peerj.7914](https://doi.org/10.7717/peerj.7914);
- handspring double somersault vault, Hiley 2015, [doi 10.1016/j.humov.2015.05.006](https://doi.org/10.1016/j.humov.2015.05.006);
- twisting somersaults, Yeadon 1993, [doi 10.1080/02640419308729987](https://doi.org/10.1080/02640419308729987);
- weights and inertias of body segments, de Leva 1996, [doi 10.1016/0021-9290(95)00178-6](https://doi.org/10.1016/0021-9290%2895%2900178-6);
- time on the table, 0.16 to 0.25 s, from a thesis by Jackson, [core.ac.uk](https://core.ac.uk/download/288391044.pdf).

Sizes of the apparatus: International Gymnastics Federation, Apparatus Norms, March 2021. Sizes of grown gymnasts:
[PMC5548172](https://pmc.ncbi.nlm.nih.gov/articles/PMC5548172) (women), [PMC6363183](https://pmc.ncbi.nlm.nih.gov/articles/PMC6363183) (men).

The gymnasts are invented. No film was copied, and no real gymnast, club or sponsor is in it.
