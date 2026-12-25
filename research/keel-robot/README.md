# Keel robot

**Status:** first research prototype, built on Keel physics stage 3 (from #1237, now carried by #1333). **Simulation only.** It connects to no real robot and must not be used with one. Every size, weight and limit is assumed; none comes from a standard, a data sheet or a measurement.

Two robot hands that play bars 1 and 2 of Chopin's op. 10 no. 1 as he wrote them, the left holding its octave while the right travels, from the same notes and fingering as #1312's animated hands. Each has a wrist that rolls, bends and turns, a palm, four fingers and a thumb that comes round to meet any of them, and that passes under them in a scale. They also plan every one of the 134 scale fingerings in C. P. E. Bach's *Versuch* of 1753, black keys included, and 279 of its other 295: chords, thirds, held notes and broken chords. All Capstan, in Keel's own physics engine.

![The right hand in Bach's G major, its thumb passing under the forefinger](images/playing.png)

## How a movement reaches a motor

| Step | File | What it does |
|---|---|---|
| 1. Movement | [`keel-movement`](../keel-movement/README.md) | What to touch, when and how hard. Shared with the animated hands |
| 2. Rehearsal | `lib/plan` | Works out every joint at every step, before anything moves, and refuses with a reason if any limit would be passed |
| 3. Player | `lib/player` | Asks for each step of the plan. It can order and stop, but not restart |
| 4. Guard | `lib/guard` | Holds every order to the limits, watches what really happens, and stops the robot. Only it can reach the motors |

`lib/frame` has the robot's shape and limits. A hand has 21 joints: the rail that carries it, a slide that moves it up to 150 mm in towards the black keys, three at the wrist, three in each finger and four in the thumb, which can also turn about its own root. A left hand is a right one in a mirror, so an angle means the same in both. A second hand is a second carriage on the same rail, under the same guard. Where every part is, and how fast any joint moves it, is worked out from the joint angles alone, as a real robot would have to. `lib/keyboard` has the keys, white and black, and the notes.

### Passing the thumb under

At a crossing the finger that holds its key stays down until the one that crosses it has landed, so the two notes join. The plan looks for a position of the whole hand (rail, slide and wrist) in which both keys are down and nothing is near anything else, and in which there is still room with the crossing finger lifted. It then tries up to 96 ways into it: the thumb turning early or late, the rail setting off early or late, the hand going in before it goes across. If a step on the way passes a limit or brings two parts within 1 mm, it tries another way; if none will do, the finger lets go sooner. A finger leaving a white key rises before the hand takes it in over the black ones.

Two things had to change for it. The hand stands 1 cm higher, because the thumb caught the front corner of the next key. And the guard no longer counts what holds a finger up from straight below as a push from the side; a push from the side still stops it at 1 N.

### Several keys at once

A finger with nothing to do moves out of the way of one that reaches, and the hand slides further in when a finger would otherwise be nearly straight, because a straight finger lands too hard. A finger that is wanted again at once lets go of its key in time, and does not set off before it has.

### Changing fingers on a key that stays down

The new finger comes down on the same key behind the first, or in front of it if it is the thumb, and only then does the first let go. The hand sets off for a place where both can reach as soon as every other finger is up. It lands about halfway through its own time, because it often has another key to leave first. The planner may not let the first go sooner, whatever else is in the way, and the checks measure the key itself.

## Safety is part of the types

The aim is that an unsafe program cannot be written, not that it is caught. These are refused by the compiler, and `refused/` holds a program for each:

- moving a motor without going through the guard, or after a stop;
- raising a limit;
- playing a plan that was not rehearsed, or rehearsing a movement that was not checked;
- starting again without the operator's key, or making a key.

The guard gives its key out once, to whoever sets the robot up, and a stop stays until that key is used.

While it runs, the guard stops the robot for: a stop asked for by anybody, no order for 25 ms, a joint too fast, a joint out of range, a joint not where it was told to be for 30 ms, more than 8 N on a fingertip, a finger or the palm, or more than 1 N against the side of a finger. It also slows a finger, along its own path, whenever it could not otherwise stop short of another finger, the palm or the bed under the keys, and does not let one sweep fast across keys it is down among. The wrist and the two hands are held apart from things in the same way. It keeps every fingertip out of the slots between the black keys, and from below the keys' tops just in front of them: a finger driven into either could jam and spring out, and no music needs it there. Stopped, it brakes and then goes slack enough to be pushed away.

**Gaps still open.**

- **The soft sleeves give to the side only.** Each part of a finger is a bone in a light sleeve on a spring, which gives up to 4 mm to either side, so a knock from the side is spread out. Up and along the bone it does not give, so a fingertip brought straight down on something hard still knocks it with the finger's whole weight; the guard only limits how fast it may be coming down. Nor does the palm give.
- Fingers that have sunk between the white keys can be pushed together by them, by up to 0.4 mm, though not by an order.
- **It now spans a ninth, not a tenth.** The hand could go lower again for wide chords, but nothing does that yet.
- Scales are played at two notes a second. At four hundred milliseconds a note and faster, plans have been refused.
- Where finger 3 goes over 4, the first note is let go before the second is down.
- **Sixteen of Bach's 295 other fingerings are refused** at half a second a sixteenth: in eleven two fingers would touch, in four a joint would leave its range, and in one the thumb would have to change speed at 110 percent of its limit. They are rows 28, 71, 76, 77, 78, 80, 207, 208, 249 to 253, 275, 276 and 293 of `bach_passages()`.
- **Nothing can take a held key from the little finger:** not the forefinger (row 275) nor the thumb (row 276). The fingers between are in the way. The planner refuses, and does not let the key up.
- A note repeated by the same finger is let go in between.
- Whoever builds the simulated world can still reach the motors through it; on a robot that is the kernel's to prevent.
- Handing the operator's key to the driving program is still possible.
- The guard is a program, and a real robot also needs a stop and limits in hardware.

## Checked

`research/keel-robot/check.sh`, after `make native`, about fifteen minutes on four cores:

| What | Result |
|---|---|
| C major, two octaves up and down, both hands, two notes a second, the thumb passing under | 58 of 58 notes, no others, none more than 9 ms out, every one held until the next is down. Hardest press 6.4 N of the 8 allowed |
| Bach's G major with its F sharps, right hand going up | 15 of 15 notes, 14 held until the next is down. Hardest press 4.5 N |
| The same in the left hand, going down | 14 of 14 notes, 12 held until the next is down. Hardest press 6.1 N |
| All 134 of Bach's scale fingerings, planned but not played, at two notes a second | All can be done. 188 of 1,364 notes let go before the next is down, most of them where finger 3 goes over 4 |
| His two whole pieces, for each hand, planned but not played | All four can be done: 5 of 78 notes let go early in either hand in G major, and 25 (right) and 26 (left) of 135 in D minor |
| His thirds (figure XLII, row 20 of the table), right hand | 12 of 12 notes, no others, none more than 4 ms out |
| His chords of three and four notes (row 241), right hand | 14 of 14 notes, no others, none more than 4 ms out |
| Held notes (figure LXI, rows 277 and 278), finger 3 taking a held E flat from the thumb, each hand | 7 of 7 notes in each, no others, none more than 16 ms out. The key stays at least 9.5 mm down while the fingers change (it would sound again from 6) |
| All 295 of his chords, thirds, held notes and broken chords, planned but not played, at half a second a sixteenth | 279 can be done. 477 of 1,640 notes let go early. `check.sh` plans one in twelve of them |
| Both hands as Chopin wrote them, bars 1 and 2 at 44 beats a minute | 32 of 32 notes, no others, none more than 4 ms out |
| How wide a hand can hold two keys | 184 mm between fingertips, a ninth (an octave is 161 mm). It was 207 mm, a tenth, before the hand was raised 1 cm for the thumb to pass under |
| The thumb round to each of the four fingertips | Meets all four, stopping 1 mm short as asked |
| The wrist rolling, bending and turning by up to 0.2 radians while a fingertip stays put | The fingertip strays 0.05 mm at most |
| The right hand alone | 31 of 31 notes, no others, none more than 4 ms out |
| Asked to hold keys with 1.5 N | 1.50 N |
| Most felt by a fingertip while playing the Chopin | 2.9 N |
| The same at 88 and at 176 beats a minute | Refused before moving: the rail would have to change speed at 131 and 266 percent of its limit |
| Both hands, the left playing the right's part an octave lower | 62 of 62 notes, no others, none more than 4 ms out |
| Both hands sent through each other at 0.6 m/s, every finger wild | They never touch |
| A post in the right hand's way | The left hand stops too, in 62 ms and 3 mm. One key starts both |
| 9 N, a key out of reach, both hands in one place, the palm, a sideways push | Refused before moving |
| Stopped by hand at 67 percent of a joint's top speed | Still in 25 ms, after 5 mm, though orders kept coming |
| Orders stop coming | Stops after 27 ms |
| A post in the way | Stops 2 ms after the first touch. It pushed with 4.8 N over 8 ms, and 5.5 N in the hardest single step (it was 9.1 before the fingers had soft sleeves) |
| A kilogram dropped on a finger | Stops |
| Two seconds or more of wild orders to every joint, twice in the air and twice at the keys | No joint passed 102 percent of its limit or its buffers, and no two fingers touched |
| Eleven more starts of wilder orders, restarted after every stop; eight of them had never been tried before | No joint passed 109 percent of its limit, and no two fingers touched; the nearest were 0.04 mm from it |
| A finger pushed past its range while stopped | The operator can start it again, and it comes back in |
| The same run twice | The same to the last bit |

## What the animated hands taught it, and what did not carry over

- **Carried over:** the notes, fingering and timing; the hand travelling between notes and never leaping; a finger holding on until its reach runs out.
- **Carried over since:** the left thumb leaving the octave's upper C to the right hand, whose first and last note it is, and taking it silently in between. Two robot hands cannot share a key.
- **Carried over since:** the thumb passing under, and Bach's fingerings, which both kinds of hand now read from one table (`keel-movement/lib/bach.cap` and `bach_passages.cap`).
- **Did not:** joint angles and muscles.
- **Worse than the hands:** no forearm or arm behind the wrist. The travelling hand holds each key 176 ms of 340, so it does not play legato. A scale at two notes a second does join its notes.

**The engine.** A wrist carrying a whole hand first shook and swung, because the engine solved each motor in turn with the joints, ten times round, and that never settled. It can now solve motors and joints together (`World.firm`, off unless asked for): the same light wrist strays 36 millionths of a radian in two seconds, where it strayed 0.78 radians before. The physics and materials thread owns the engine and has been told. Fingers driven into each other once made the physics engine stop with an overflow. The guard no longer lets an order do that, and the physics and materials thread sent a fix, which is in this pull request (`keel-physics`: `body`, `joint`, `solve`).

**Soft sleeves.** The post meets the little finger along its whole side, not at the tip, so a tip sprung end-on, as first planned, would not have helped. Each sleeve weighs 8 g and stands on 3,500 N/m. The sleeves sway by themselves as a finger speeds up, which the joints do not show, so the guard now keeps fingers 0.8 mm apart where it kept 0.2, and the checks measure between the sleeves themselves. In eight fresh random starts none touched; the least room was 0.1 mm.

**What twelve more random starts found.** The checks had all passed, and still three things were wrong. A finger carried by the wrist met the side of a key at 239 percent of its speed limit, because the guard looked only at what the finger itself was doing. Two fingers met because the guard judged by the way each was moving at that moment, and a quick finger soon moves another way; it now follows the whole way each would take to a standstill, and sends no speeds from which two fingers would meet. And after a motor had once given all it had, the new solver took it in turn again for one step in two, so that a finger told to stay still shivered.

**Nothing goes through anything** is now a rule of the physics engine itself (#1358), and is in this pull request too. It allows a fingertip to sink in by 0.6 mm under load. The guard asks for more, that fingers do not touch at all, so the rule changed none of these results.

**What the black keys brought out.** The check of wild orders failed as soon as there were black keys, several times over. The guard knew only how high the white ones stand. Fingers were driven into the slots between the black ones, jammed, and sprang out at more than four times their speed limit; others caught on the front corner of a white key. Then the wrist's weakest motor could not hold the hand when the carriage made its hardest stop, and once that motor alone was made stronger, the wrist shook. All three are alike now. Last, a light part was set spinning too fast for the engine to count, which the physics and materials thread had already fixed. A held key was also pressed with 0.64 N instead of 1.5 while the hand slid over it, because the finger was told the exact place where the key stops.

**The films were mirror images** until 26 December 2026, low notes on the wrong side: the renderer's third axis runs the other way. The robot itself was right.

**Mistakes on the way.** The first version of that solver let a motor pull far harder than it can before cutting it back, which overflowed the engine when two fingers jammed; it now cuts back first. A fast finger could sweep into the side of a key, so the guard now slows it there. Two motors side by side struck each other when the little finger swung wide, so they are shorter. A held key was first pressed with 2.3 N when 1.5 was asked: aiming at a place below a key that grips the fingertip set the finger's two motors against each other. The knuckles were first so light that the engine's motors shook; the motors now sit behind them, as they would. And a joint pushed just past its range could never be started again, which a check of wild orders had been hiding: it was stopped nearly all the time it claimed to be running. A finger letting go was swept against the side of the next key with nearly 8 N, unnoticed until the guard could feel a push from the side; now it lifts clear first.

## What comes next

A skill is finished only when both the animated hands and the robot hands can do it (David, 25 December 2026).

| Order | Skill | What it needs that is not here |
|---|---|---|
| 1 | Concertina | An arm that can place the wrist anywhere; presses in any direction; moving tracks. #1312 has a tune ready as a checked movement (`shanty_asked`) |
| 1 | Tin whistle | The same arm, and a grip. See below |
| 2 | Ropes: grip, haul, tie | A grip, tried on something first; friction by material; a limit on pull. `keel-k7`'s rope hangs and pulls but does not wrap or knot |
| 3 | Cooking and preparing vegetables | Tools. See knives, below |
| 4 | Construction work | Arms, heavy loads, impact and vibration |
| - | Ball skills, in `keel-ball` | A fast arm, whose figures #1373 has; a palm that may be pressed on purpose; contact sensed within a millisecond |

**Tin whistle.** #1312 has Amazing Grace as a checked movement (`pipe_asked`, 47 touches). As it stands the plan refuses all 47: they rest on a thing with a frame of its own, and this robot only presses straight down on what stands still. The fingers themselves are not the difficulty. Tried once by hand, planned and not played, with the tube lying flat before the robot, no thumbs, and one hand at a time, either hand can cover and open its three holes for the whole tune, 21 and 24 touches, none let go early, if a finger comes down at 300 mm/s at most. At the speeds the animated fingers reach, up to 627 mm/s, a knuckle would pass 125 percent of its limit. Both hands cannot do it from one side, as they hang from one rail: on a whistle they come from opposite sides of the tube, with the thumbs beneath to bear it. So it needs the arm first.

**Knives.** A blade's force and speed limits cannot be the hand's. A knife should be a tool with its own lower limits, a zone it may not leave, and a rule that the holding hand stays out of its path. A stop must keep hold of it: a robot that goes limp would drop it.

## What it needs from the rest of Capstan

- **From Schooner (#1359):** its motion gate should replace this guard's limits and stop, so that there is one of them. It is a separate program from the player, as this guard cannot be.
- **From actors:** the player and guard as separate actors, bounded messages where the newest order replaces the last, a stop that goes ahead of everything waiting, a deadline each cycle, and no pause for collecting garbage in the guard. The guard already runs without actors.
- **From the physics engine:** friction by pair of materials. Contact force as a reading has since been written (`felt.cap`, #1358).

[Keel's Acceptable Use Policy](../keel-k7/ACCEPTABLE-USE.md) applies. The notes are from the first French edition as encoded by the Fryderyk Chopin Institute (CC BY 4.0), taken from #1312.
