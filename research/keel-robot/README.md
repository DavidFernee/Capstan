# Keel robot

**Status:** first research prototype, built on Keel physics stage 3 (from #1237, now carried by #1333). **Simulation only.** It connects to no real robot and must not be used with one. Every size, weight and limit is assumed; none comes from a standard, a data sheet or a measurement.

Two robot hands that play bars 1 and 2 of Chopin's op. 10 no. 1 as he wrote them, the left holding its octave while the right travels, from the same notes and fingering as #1312's animated hands. Each has a wrist that rolls, bends and turns, a palm, four fingers and a thumb that comes round to meet any of them, and that passes under them in a scale. They also plan every one of the 134 scale fingerings in C. P. E. Bach's *Versuch* of 1753, black keys included, and 279 of its other 295: chords, thirds, held notes and broken chords. All Capstan, in Keel's own physics engine.

The same hands can also hang on two arms at a table. There they take things between the thumb and two fingers, lift them, carry them across, turn them and put them down, both arms at once.

They also haul on a light line that hangs from overhead, hand under hand, and let its load back down. [Hauling on a line](#hauling-on-a-line) says how.

They slice a vegetable: one hand holds it and the other has the knife. [Slicing](#slicing) says how, and what keeps the blade away from everything else.

Both arms together also hold up a tin whistle and finger a whole tune on it, the one that #1312's animated hands play. [The tin whistle](#the-tin-whistle) says how, and what stands in for a player's mouth.

They also play an Anglo concertina, strapped one to each end, with fingers on its buttons and the bellows between them: the whole of *The Drunken Sailor*, touch for touch as the animated hands do. [The concertina](#the-concertina) says how.

One arm can carry a detector and a blade instead, and clear a simulated lane of buried stand-ins. [Mine clearance](#mine-clearance) says how, and why that is not real clearance.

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

### Arms, and taking hold of something

`guard_on_arms` puts each hand on an arm instead of the rail: a shoulder that turns and lifts, an elbow, and the same wrist. The arm, 28 cm to the elbow and 25 cm on to the wrist, has six joints, so any place and direction of the palm that it can reach has an exact answer. `keel-movement/lib/carry_asked` says what is to be done: a block of this size and weight, from here to there, turned so far. `lib/carry` works out how, and goes through all of it, both arms together, before any motor turns.

- **Coming in.** The hand comes from above, then along the faces it will hold, so that nothing sweeps across them.
- **Holding.** The thumb and every finger joint but the knuckles keep their places. The knuckles of the two fingers only push, with twice what holding the weight needs. A finger that has gone further in than the other pushes a little less, so the block does not turn between them.
- **Lifting starts 60 ms after touching.** A firm thumb wedges a heavy block against the table if it waits, and the guard feels that as a push from the side.
- **Putting down.** It lets go 3 mm above the table, because the block hangs a little out of true.
- **What it refuses:** anything over about 120 g, out of reach, too soon after the last, or that would bring the two arms within 15 mm of each other.

The guard keeps the arms 10 mm apart, off the table and off their own forearms, whatever is ordered. One stop and one key cover both. Stopped, an arm holds itself up; and if a finger is still pressed hard against something, the shoulder or elbow draws it straight back, at 10 mm a second and no more than 5 mm, so that nothing is left pinned.

### Hauling on a line

A line 8 to 12 mm thick comes down from a block, with up to 120 g on its other end: a small flag's halyard. `keel-movement/lib/haul_asked` says the movement and `lib/line_hung` is the line. The arms haul at 22 mm a second, 14 cm to a hold, and then let the load back down the same way, so nothing is dropped.

- **The grip.** The middle finger stands on one side of the line and its neighbours on the other, so that they make a groove. They stand still. Only the thumb pushes, with twice what the load needs, and the line stays in the groove.
- **Changing hands.** Both hands hold for half a second before the first lets go.
- **Looking.** The line hangs up to about 1 cm from where it should be, so the arriving hand is shown where it is, to half a millimetre, up to 50 ms before it takes hold. A camera would do that; here the simulation says it. The hand goes there, no more than 15 mm out of its way, takes hold, and brings the line back to its place at 2 mm a second.
- **Meeting it.** The arriving thumb closes with a third of its push, in case the line is nearer than it looked.
- **What it refuses:** more than about 120 g, a line out of reach, and arms that would meet.

**A stop keeps hold.** Until this was built a stopped hand went slack, and dropped what it held. Now a hand that was holding something goes on holding it, no harder than before, whatever is ordered after. It goes slack if its fingers close by more than about 6 mm, as when the thing is taken away, or if that hand had met too much force.

### Slicing

A cucumber 22 to 30 mm thick lies on a board. The left hand holds it and the right takes a knife from its stand, cuts slices of 4 to 12 mm, and puts the knife back. `keel-movement/lib/slice_asked` says the movement, and `lib/board` is the board, the food, the knife and the cut.

- **The knife** has its handle right above its blade, as the Inuit ulu does. With a chef's knife what pushes up on the blade turns the hand, and this hand holds only with its fingertips.
- **The cut** is as in the animated hands: so many joules for each square metre of new surface, more in the skin (Atkins's rule and the cucumber's figures are given in `keel-hands`, #1312). Pressed straight down, this one would take about 4 N. The blade is drawn 8 mm for each 1 mm that it goes down, so about 0.6 N down and 1.4 N along is the most it needed. A slice takes 4 to 6 seconds. It comes off only when the edge has gone right through to the board.
- **The grip:** the thumb on one side and four fingers on the other, set at two heights, so that the handle does not slowly roll over between them.
- **The board** has two low ledges, and the food lies between them. Without them the blade dragged it against the holding fingers.
- **Afterwards** the flat of the blade sweeps the slice aside, or the next cut would catch on it.
- **Putting it back.** Once the last slice is off, the robot is shown where the knife's handle is, to half a millimetre, as a camera would, and makes up for what has slipped in its fingers.

**The blade has rules of its own,** in the guard, whatever is ordered and whether or not it is held:

- No part of the other arm comes nearer to its edge than 40 mm, whichever of them moves. Nearer than 25 mm, everything stops.
- It is moved at no more than 30 cm a second, and stops everything at one and a half times that.
- The guard can be told of a blade once, and nothing makes it forget.
- Stopped in the middle of a cut, the hand keeps the knife.

The guard cannot see people. A blade near anybody needs more than this.

### The tin whistle

`lib/piping` plans it and `lib/whistle_stand` is the whistle: a 35 g tube with six holes, whose mouthpiece sits in a soft rubber socket on a stand, as a robot has no lips. `keel-movement/lib/whistle_asked` says what is to be done: for each note, which holes to shut, when, and how hard.

- **From opposite sides.** The left hand comes to the upper three holes from its side and the right hand to the lower three from its own, each finger across the tube. The planner tries some 400,000 ways each hand could lie, keeps those that can shut and open every hole, and picks the best pair that stay 10 mm apart.
- **The thumbs bear it.** They come up beneath the tube first and lift it off its rest. Each thumb gives no more than its own fingers push down with and half a newton over; were both to stand firm, one of them would bear nearly everything.
- **Fingers come down slowly,** at 90 mm/s where the animated ones reach 627, but they land at the same moment. Just before that they go soft, in case the hole is a little nearer than it should be. After that a knuckle only pushes, with what was asked, or 1 N if that was less: the animated hands' lightest touches, 0.6 to 0.85 N, only just fill a hole.
- **A hole is shut only if it is.** Nothing is told that a finger is on its hole. The pad is flattened by how hard it is really pushed, and whatever part of the rim that does not reach leaks. How soft a pad is comes from [fingertips measured on glass](https://pmc.ncbi.nlm.nih.gov/articles/PMC4191101).
- **What it refuses:** a note the whistle does not have, a tune too quick to open the holes in, fingers that together push harder than 4 N, a whistle nobody's thumb is under, or that is waved about, or out of reach.

### The concertina

`lib/squeezing` plans it, `lib/squeezebox` is the instrument, and `Squeezer` in `lib/player` plays. The instrument is two ends of 450 g, twenty sprung buttons and one more that lets air by, and the air between: a spring that leaks through the reeds of whichever pads are lifted. `keel-movement/lib/shanty_asked` says which button, when, for how long, and how hard the ends are to be pulled.

- **The hands hold it up.** Each palm is strapped to one end and nothing else touches it. A person straps it on, with the robot standing still.
- **The right arm goes by feel.** How far the bellows go is up to the air, so the arm is not sent to a place but asked for a pull, like a player. It feels its strap and goes faster or slower until that is what it feels. It moves some 40 ms later than it is told, so it is told by what will be wanted, and what the strap will bear, by then.
- **Fingers follow the straps.** A pull of 12 N stretches a strap by 1 mm, which takes the buttons that far from the fingers. They go after them, or the pads would open only two thirds of the way.
- **The thumb lets air by** at the one moment the animated player's does, 12.9 seconds in, when the bellows are wide and have to come in faster than two notes allow.
- **What it refuses:** a button that is not there or is another finger's, one button again and again too quickly, a pull of more than 16 N, ends that are bent apart, a tune that runs out of bellows and does not let air by in time, and an instrument out of reach or down on the table.

### Mine clearance

**A simulation with harmless stand-ins. It clears no real ground, and nothing here makes a real robot safe near a mine.** Real clearance needs accredited people, tested equipment and an independent check of the ground afterwards ([IMAS 09.10](https://www.mineactionstandards.org/fileadmin/uploads/imas/Standards/English/IMAS_09.10_Ed.2_Am.6.pdf)). What is buried here is plain solid blocks and balls that count how hard they are pressed. No real mine is modelled, inside or out, and nothing says how to disarm one: the robot finds, uncovers, marks and stops.

One arm carries a tool bolted to the back of its palm (`guard_with_tool`): a detector, and a flat blade 6 cm wide on a spring that gives the way it is pushed along. `lib/ground` is the field and `lib/clearance` is the work. How it sweeps and digs, as strokes, is in `research/keel-movement/lib/search_asked.cap` with the other shared movements. The work follows published humanitarian practice ([Lebanon's NMAS 09.13](https://lebmac.org/wp-content/uploads/2025/01/LEBANON_NMAS_09.13_Minefield_Clearance_E3.pdf) and [Andy Smith's notes on excavating](https://www.nolandmines.com)):

1. **Try the detector on this ground first,** over a test piece as faint and as deep as anything it must find, and over nothing. If it cannot tell them apart, the robot refuses to search.
2. **Search** a lane 1 m wide, and 10 cm past each side, in rows 5 cm apart. Each strip overlaps the last, and the base stands only on ground already searched.
3. **Mark** every signal with paint from above, so nothing is planted in the ground. Scrap is treated like anything else.
4. **Dig in from the side.** A hole 16 cm wide goes down to 15 cm, starting at least 15 cm short of the signal and further if the ground there is not quiet. Then level bites go on towards it, at 2 cm a second near it.
5. **Stop at the first firm touch,** at 2 N, and draw back level.
6. **Lay it bare without touching it.** A small jet of air beside the detector blows the loose sand off, from 6 cm above the ground, to 3 cm below the thing's top, or up to 6 while part of its top is still covered. Then look, watch it for four seconds, look again, mark the place, go back half a metre and wait for people.
7. **Search again** once they have been, and call the lane clear only when the detector has been over all of it and heard nothing.

The blade has its own limit in the guard, 3.5 N where a fingertip may push with 8. It may go no deeper than 16 cm, and near the ground no faster than 15 cm a second, or 4 downwards. In clearance it goes down only into an open hole, or slantwise in ground that was quiet. The robot never decides that something is harmless: whatever it touches, it waits for a person.

**Schooner's Mine Clearance.** The rules that a robot cannot get round belong in a program of their own: `kernel/robot/mine_clearance.cap` in #1359, whose measurements are this arm's. So every joint movement of ten whole searches here was put to that module, one order at a time: 2,577,077 orders, and it accepts them all. Five finds were handed over to people in the course of that; asked to start again before anyone had seen to one, it refused. It works out for itself where the blade's edge is, and has it within a hundredth of a millimetre or so of where this program does.

At first it refused two things, both of them this program's faults, now mended. After a touch the blade rose once it had drawn back 30 mm from where it came to rest, a hair less than 30 from where it touched: it now draws back 36 (`CLEAR_BACK`). And before people came the base backed half a metre, which could leave the arm 472 mm from the find, not 500: it now backs 600 mm (`BACKS_AWAY`). Two things to know about this trial. The base is simply elsewhere in this simulation, so for the module it was rolled there at up to 0.4 m/s. And the module was asked afterwards, by hand: it does not yet stand between this program and its motors, and `check.sh` does not try it.

**What the people are told.** Each find comes with a picture from above and a note (`lib/findings`; `finds.sh` makes four). The note always begins "TREAT AS LIVE". It gives the outer shape in plain made-up words (ball, puck, box, bar, roller, bit of something, or not sure), the width, the depth of the top, the least it can be tall, which way it leans and how far, whether it moved while it was watched, and whether something else lies beside it. No real thing is named or compared with, no word says harmless, and nothing in the robot reads the note. That something has shifted is known only if it shifts while watched: where it lay in earlier years cannot be told.

Of 2,400 random shapes laid bare by hand, balls, drums and boxes 4 to 15 cm across and leaning up to 20 degrees, 2,398 were named rightly, 2 were "not sure" and none was named wrongly. Their tops were given to within 2 mm, their widths to 8 mm and their lean to 1 degree. That is only as good as the camera, which is assumed.

**How fast it is, in the simulation.** Rolling the base forward takes no time here, and neither does taking away what is dug, which simply vanishes. Charging, dust, weather, clearing plants and the people's own work are not counted either, so a real one would be slower.

| | |
|---|---|
| Quiet ground | 42 s for each strip 15 cm deep across the 1 m lane: about 12.8 m² an hour |
| Each signal, scrap or not | about 7 minutes: 5 digging in from the side, 1½ laying bare, looking and marking, and most of 1 searching that strip again |
| So with one signal in every 10 m² | about 11 m² an hour |
| With one in every square metre | about 5 m² an hour |

The minutes for a signal are the mean of eight in four fields nobody picked, none of which had anything missed, and went from about 6 to about 8½. A small bit of scrap 12 cm down took the longest. Of the eight, one, a bit of scrap a centimetre or two across, could not be laid bare, and its note said only that something is there. On quiet ground the sweep sets the pace: the detector hears a small patch, so it crosses the lane in rows 5 cm apart. A wider detector would save the most there, and telling scrap from a find without digging would save the most elsewhere; the robot does not try to.

For comparison, GICHD found that a person with a detector most often clears [20 to 25 m² a day](https://www.gichd.org/fileadmin/uploads/gichd/Publications/Operational_Efficiency_in_Mine_Action.pdf), and that a machine such as a flail works over [3,000 to 15,000 m² a day](https://gichd.org/fileadmin/uploads/gichd/Publications/MechDem-Handbook-2009.pdf) of ground that suits it, usually with people or dogs following. Those are on real ground and this is not, so the comparison shows only rough size.

### Several keys at once

A finger with nothing to do moves out of the way of one that reaches, and the hand slides further in when a finger would otherwise be nearly straight, because a straight finger lands too hard. A finger that is wanted again at once lets go of its key in time, and does not set off before it has.

### Changing fingers on a key that stays down

The new finger comes down on the same key behind the first, or in front of it if it is the thumb, and only then does the first let go. The hand sets off for a place where both can reach as soon as every other finger is up. It lands about halfway through its own time, because it often has another key to leave first. The planner may not let the first go sooner, whatever else is in the way, and the checks measure the key itself.

## Safety is part of the types

The aim is that an unsafe program cannot be written, not that it is caught. These are refused by the compiler, and `refused/` holds a program for each:

- moving a motor without going through the guard, or after a stop;
- raising a limit;
- playing a plan or a tune that was not rehearsed, or rehearsing a movement that was not checked;
- starting again without the operator's key, or making a key.

In mine clearance the same goes for these, each refused by the compiler too:

- digging at, or touching, what was laid bare and described, or writing a note that the camera did not give;
- digging where the detector heard nothing: only the detector makes a signal, and only a signal can be dug for;
- touching, moving or digging near what was found: no function takes one, and while it lies there the robot neither searches nor digs;
- going on without the people who were called: their key is given out once, like the operator's;
- calling ground clear without a search of all of it.

The guard gives its key out once, to whoever sets the robot up, and a stop stays until that key is used.

While it runs, the guard stops the robot for: a stop asked for by anybody, no order for 25 ms, a joint too fast, a joint out of range, a joint not where it was told to be for 30 ms, more than 8 N on a fingertip, a finger or the palm, or more than 1 N against the side of a finger. It also slows a finger, along its own path, whenever it could not otherwise stop short of another finger, the palm or the bed under the keys, and does not let one sweep fast across keys it is down among. The wrist and the two hands are held apart from things in the same way. It keeps every fingertip out of the slots between the black keys, and from below the keys' tops just in front of them: a finger driven into either could jam and spring out, and no music needs it there. Stopped, it brakes and then goes slack enough to be pushed away.

**Gaps still open.**

- **The line is light, and so is its load.** A person hauls with the whole hand round the rope; this grip is of fingertips, and cannot do heavier work. The line does not slip through the hands, wrap, or knot, and nobody makes it fast at the end: the load is let back down.
- **How stiff a line is was not measured or found.** Its weight (80 g a metre), its resistance to bending and twisting, how the pads rub on it (0.6) and how far a soft pad resists its rolling (0.5 mm) are assumed, and the grip depends on them.
- **The line creeps through the hold,** and in a haul and back of half a minute it was up to 8.5 mm from where it should have been. The checks allow 10 mm. They first allowed 4, which was a guess made before anything had been hauled.
- **The knife rocks in the fingers** as it is drawn, by up to about 18 degrees, and leans, and it slips a few millimetres. Slices come out up to 1.1 mm thinner than asked.
- **Slicing is of one soft thing.** No carrot, potato or onion, no chopping, peeling or point of a knife, no food that rolls, and no moving the holding hand along: it slices the end that it does not hold. A person's grip on a chef's knife needs the whole hand. How the food gives and rubs is assumed, slices do not cling to the blade, and the robot is told where everything is.
- **The guard is told where the blade is** by the simulation. A real one would need a camera, or a sensor in the handle.
- **The arms carry only upright blocks,** square in plan, tried from 25 to 50 mm wide, 100 to 140 mm tall and 15 to 120 g. The robot is told where the block is, how wide and how heavy. It cannot see or feel for it, and unless it has been stopped, nothing notices a block that slips or is dropped.
- **Many errands are refused:** in the checks, up to six pairs drawn at random were refused before one could be done, most often a wide, heavy block. The refusal comes before anything moves.
- **Held things turn a little on the way,** up to 0.09 radians (5 degrees) more or less than asked, and are put down up to 5 mm out.
- On the arms, wild orders have made two fingers of a hand touch, by up to 0.3 mm, mostly when pressed on the table. At the piano they never have.
- The arms' rules cover each other, the table and their own forearms, and nothing else that stands about. Meeting anything else stops them, by touch.
- **The whistle is not blown.** The robot only fingers it. The socket stands in for lips and is assumed, like the whistle's weight and the robot's pads being as soft as a person's. Whether the notes sound was worked out afterwards, from how far each hole was open.
- **The robot is told where the whistle is.** It does not look or feel for it, pick it up, or notice a leak and press harder.
- **The whistle stays still.** A player who sways with the tune cannot be copied yet.
- **The concertina is strapped on, not picked up,** and is straight across in front of the robot. What its ends and straps weigh and give is assumed, and its folds neither sag nor push sideways.
- **It plays what it is told.** It does not hear a wrong note, or feel that a button is stuck. When to let air by is part of the tune; the animated player decides that for itself, by feel.
- **The minefield is far kinder than a real one.** The sand is level, dry and even, with no stones, roots, slopes, wet or plants. What is cut loose vanishes, where a real robot would have to lift it out, and the sides of a hole stand by themselves.
- **The air jet and the camera are assumed.** The air takes dry sand away at 6 cm a second and pushes on a thing with no more than 0.3 N. The camera measures depth to 1 mm, tells sand from other things 99 times in 100, and is not troubled by dust, mud, rust, roots or shadow. A thing deeper than about 13 cm that leans is not laid bare all over, and is called "not sure".
- **The detector is ideal,** a sixth power law with a little noise. Anything it does not hear at 13 cm is not found, and is only noticed if the blade happens to touch it. There are no tripwires, and nothing on the surface is looked for.
- **How the base moves is not simulated.** With its arm up it is simply somewhere else, always on ground already searched.
- The touch that is safe, 5 N, is an assumed number for every stand-in. It says nothing about any real mine.
- **It is slow:** four to seven minutes a hole.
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

`research/keel-robot/check.sh`, after `make native`, about two hours on four cores:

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
| One arm: a 100 g block lifted 12 cm, carried 15 cm and turned by 0.5 radians | Put down 2.8 mm from where it was asked for, turned 0.49 radians. The thumb felt 98 percent of the push asked for, and no fingertip more than 2.5 N |
| Two arms at once, a block each, 60 g and 100 g | Put down 0.1 mm and 2.9 mm out. The arms came no nearer to each other than 19 cm |
| Two arms, two errands each, 30 g to 100 g | All four put down within 3.3 mm. No joint went at more than 47 percent of its greatest speed |
| Errands nobody picked: both arms, random weights, sizes, places and turns | Twelve starts run by hand, 24 blocks of 37 to 119 g, all put down within 5 mm. The check keeps two of the starts that found faults |
| A block out of reach, 400 g, the wrong hand, two too close together in time, arms that would meet, a grip on something fixed | Refused before moving |
| A post in one arm's way | Both arms still in 87 ms, of the 200 allowed. One key starts both |
| Two arms told anything at all, as fast and as hard as they can, restarted after every stop | Seven starts, and since then two more never tried before: no nearer to each other than 9.7 mm (the guard aims for 10), nothing below the table but a fingertip pressed on it, by 0.5 mm, no joint above 101 percent of its limit. The check keeps three |
| The tin whistle: *Amazing Grace* to the tune "New Britain", 35 notes in 34 seconds, as the animated hands play it | Every hole shut to within 0.04 mm or open by 2 mm, as each note needs, from 60 ms after it begins until 30 ms before it ends. The hands bore the whistle all through, never more than 1.5 mm from its place. No fingertip felt more than 4.1 N |
| The same, listened to: how far each hole really was open, blown through #1312's simulated whistle by hand, not in the check | All 35 notes sound, each within 18 hundredths of a semitone of true, 75 ms after they begin at the latest. That whistle's own top two notes, B and A, are 80 to 90 hundredths flat however well they are fingered. This tune does not use them |
| Its first bars with the whistle higher, nearer and sloping more | 8 of 8 notes |
| Tunes, tempos, places and slopes that nobody picked, 12 notes each | Eight starts run by hand, 96 of 96 notes, two of them since the last change (that no finger pushes with less than 1 N). The most a finger felt from the side was 87 percent of what stops the robot. The check keeps one more |
| Stopped by hand as fingers are landing | Both arms are still in 2 ms and the whistle stays where it was. The hand braces for 40 ms, with up to 6.1 N at a fingertip of the 8 allowed, and then goes slack: under 0.6 N from a tenth of a second on |
| A note the whistle has not, a tune too quick, fingers too strong for a thumb, no thumb, a finger on another hole or on the side, a whistle that is waved about, 85 cm away or on the table | Refused before moving |
| The concertina: the whole of *The Drunken Sailor*, 119 notes and one press of the air button in 20 seconds, as the animated hands play it | All 120 pads open, with the air going the right way for the note, from 40 ms after each began until 46 ms before its end, and no other pad open. The ends were never more than 19 mm from where the animated hands had them. No strap bore more than 19.7 N of the 25 allowed, no fingertip more than 1.1 N. 37 notes end up to 36 ms early, because the same finger is soon wanted again |
| The same, listened to: the air's push and every pad as they really were, through #1312's simulated reeds by hand, not in the check | All 119 notes sound on the right reed, within a fifth of a second of being pressed, and nothing else does |
| Its first bars with the instrument higher, nearer and to the right | 31 of 31 notes |
| Tunes, pulls, tempos and places that nobody picked, twelve beats each and then the air button | Eight starts run by hand, 175 of 175 notes. Up to eight tunes in a row were refused before one that could be done. The pull is within 1 N of what was asked while notes sound; counting the turns of the bellows it was up to 1.7 N out on the average. The check keeps one of them |
| Eight low buttons let go at once with the bellows wide, by hand, not in the check | The bellows turn round, with 19 N in the straps |
| Stopped by hand in the middle of a chord | Both arms are still in 4 ms and the bellows go 1 mm on. The hands brace for 40 ms and then go slack, and the raised thumbs sink against the first fingers within 0.42 s |
| A button that is not there or is another finger's, a finger between two, one button too quickly, a pull of 20 N, no air left, bent ends, one end alone, 85 cm away or on the table | Refused before moving |
| Hauling: 120 g, three times and back down | Lifted 42 cm and put back on the ground, never more than 4.7 mm from where it should be; the hardest press 2.7 N of the 8 allowed |
| Hauling: 60 g with the arms 60 cm apart, twice and back down | The same, within 3.7 mm |
| Hauling: loads, lines and places that nobody picked | Three run by hand, 63 to 107 g, all put back on the ground, within 8.5 mm. The check keeps one |
| Hauling: stopped halfway | The hand keeps hold, and the line moves 0.2 mm in two seconds, though orders kept coming |
| 400 g or 140 g on the line, a line taken hold of 90 cm up or 70 cm ahead | Refused before moving |
| Slicing: four slices of 10 mm | They came off 9.3 to 10.2 mm thick, and the knife went back 0.6 mm from its place, of the 5 allowed. The hardest press on a fingertip was 3.6 N of the 8 allowed |
| Slicing: three of 5 mm, with everything turned by 20 degrees | They came off 4.4 to 4.7 mm thick, and the knife went back within 2.3 mm |
| Slicing: vegetables, cuts and places that nobody picked | Five run by hand, slices of 5.3 to 8.4 mm from food 23 to 26 mm thick: every one came off, 1.1 mm thinner than asked at the most, and the knife went back within 2.3 mm of its place. The check keeps one |
| Slicing: stopped 14 mm into a cut | The hand keeps the knife, which moves 1.3 mm in two seconds |
| Slicing: the other arm told to go for the blade, for three seconds | Kept 40 mm away |
| Slicing: somebody else brings the knife to that arm | Everything stops with the edge 25 mm away |
| Slicing something 5 cm thick, up to the holding hand, or 85 cm away | Refused before moving |
| Clearing: an empty lane | Searched, nothing dug, called clear |
| Clearing: a ball at the lane's edge 12 cm down, a block just under the surface, a 1 cm ball of scrap, scrap and a stand-in 12 cm apart | Each found, touched from the side with 2.3 N at most of the 5 allowed, marked, and left for people |
| Clearing: strange, strong ground that people must see to | Dug to, nothing felt, and people called all the same |
| Clearing: ground that hides 60 percent of every signal | Refused before searching |
| Clearing: fields nobody picked, up to 30 cm long, whose ground hides up to 20 percent | Twelve run by hand, all called clear: 29 things hidden, none missed, the hardest press 2.56 N. Eight ran just before the engine's last mend, below; the other four, one of which is the field that found that fault, ran after it. The check keeps one more |
| The same run twice | The same to the last bit |

## What the animated hands taught it, and what did not carry over

- **Carried over:** the notes, fingering and timing; the hand travelling between notes and never leaping; a finger holding on until its reach runs out.
- **Carried over since:** the left thumb leaving the octave's upper C to the right hand, whose first and last note it is, and taking it silently in between. Two robot hands cannot share a key.
- **Carried over since:** the thumb passing under, and Bach's fingerings, which both kinds of hand now read from one table (`keel-movement/lib/bach.cap` and `bach_passages.cap`).
- **Did not:** joint angles and muscles.
- **Worse than the hands:** at the piano the hands ride on a rail, not on the arms. The travelling hand holds each key 176 ms of 340, so it does not play legato. A scale at two notes a second does join its notes.

**What the tin whistle brought out.** The whole tune played to its end with no stop, and then 10 of its 35 notes turned out to leak. The tube had crept along under the fingers by a tenth of a millimetre a second. Neither firmer thumbs nor more friction helped: the engine was again not working the touches out finely enough for something so light, and it now goes round them 80 times a step (`World.passes`). Before that, fingers that came down hard had tripped the guard's limit on a push from the side, which is why they land slowly and soft. A tune picked at random then came within 2 percent of that limit, and touched the whistle's rest, whose edge stood too near. Fingers now land more slowly still, and the rest slopes with the tube.

**What the concertina brought out.** At first the arm shook against the shut air, and then the pads would not open and the bellows lagged. Most of that was one mistake: the air's push was handed to the engine in the wrong units, and was four times too strong. The tune then stopped 13 seconds in, every time, with the straps at their limit: the animated player lets air by there with a thumb, and this instrument had no button for it. With one, the tune ran to its end with 118 of its 120 notes right. The last two went quiet for 30 ms as the air button shut, because the arm drew back from the jolt too late and too far. Looking 40 ms ahead rather than 25, and a gentler hand, cured that.

**The engine.** A wrist carrying a whole hand first shook and swung, because the engine solved each motor in turn with the joints, ten times round, and that never settled. It can now solve motors and joints together (`World.firm`, off unless asked for): the same light wrist strays 36 millionths of a radian in two seconds, where it strayed 0.78 radians before. The physics and materials thread owns the engine and has been told. Fingers driven into each other once made the physics engine stop with an overflow. The guard no longer lets an order do that, and the physics and materials thread sent a fix, which is in this pull request (`keel-physics`: `body`, `joint`, `solve`).

**Soft sleeves.** The post meets the little finger along its whole side, not at the tip, so a tip sprung end-on, as first planned, would not have helped. Each sleeve weighs 8 g and stands on 3,500 N/m. The sleeves sway by themselves as a finger speeds up, which the joints do not show, so the guard now keeps fingers 0.8 mm apart where it kept 0.2, and the checks measure between the sleeves themselves. In eight fresh random starts none touched; the least room was 0.1 mm.

**What twelve more random starts found.** The checks had all passed, and still three things were wrong. A finger carried by the wrist met the side of a key at 239 percent of its speed limit, because the guard looked only at what the finger itself was doing. Two fingers met because the guard judged by the way each was moving at that moment, and a quick finger soon moves another way; it now follows the whole way each would take to a standstill, and sends no speeds from which two fingers would meet. And after a motor had once given all it had, the new solver took it in turn again for one step in two, so that a finger told to stay still shivered.

**Nothing goes through anything** is now a rule of the physics engine itself (#1358), and is in this pull request too. It allows a fingertip to sink in by 0.6 mm under load. The guard asks for more, that fingers do not touch at all, so the rule changed none of these results.

**What the black keys brought out.** The check of wild orders failed as soon as there were black keys, several times over. The guard knew only how high the white ones stand. Fingers were driven into the slots between the black ones, jammed, and sprang out at more than four times their speed limit; others caught on the front corner of a white key. Then the wrist's weakest motor could not hold the hand when the carriage made its hardest stop, and once that motor alone was made stronger, the wrist shook. All three are alike now. Last, a light part was set spinning too fast for the engine to count, which the physics and materials thread had already fixed. A held key was also pressed with 0.64 N instead of 1.5 while the hand slid over it, because the finger was told the exact place where the key stops.

**What the line brought out.** Two fingers and a thumb held it for 11 cm, and then it rolled out from between them. Three fingers that lean either way and push it against a still thumb lasted longer, and still lost it at one place or another, however they were set; pushed harder, it left sooner. Turned round, with the fingers still and only the thumb pushing, one hand held it all the way down. The next hand then took hold crookedly, because the line hung a few millimetres aside, and lost it: now it is shown where the line is. Some of the trouble was in the simulated line itself. It could be twisted at no cost, which no real line can, and it was so thin that the engine could not count how easily a pad's softness stops it rolling (`rolls_` in `solve.cap`, mended). 150 g, tried first, pushed a finger or the thumb aside with more than it may bear, so 120 g is the most.

**What the knife brought out.** The first knife's handle was 9 cm above its edge, and the pull along the blade tipped it in the fingers at once; it is 4.5 cm now. A gentler draw, 8 to 1 where it was 5 to 1, helped too. Next the robot stopped itself 3 mm into every cut, because a finger was pushed sideways: not one on the knife, but the other hand's thumb, against which the blade was dragging the food. The ledges cured that. The second cut then failed on the first slice, which was still in the way. After four good slices the knife caught on its stand going back, and when the stand had a mouth that opens outwards it went in and fell over as it was let go; under the mouth there is now a close slot. The checks first allowed 3 mm between where the knife stood and where it is put back, which was a guess; 3.2 was measured with the knife well in its stand, and they allow 5. After four slices it was 6 mm off. So the robot was shown where the knife is, and that alone was no better: shown it between the slices, it pushed a finger too far aside and stopped itself, and shown it only at the end, it put the knife back within 1 mm, and the knife then leaned over by 12 degrees in a stand that was too loose. The slot is deeper and closer now. The first one of those was too close, and a knife a little askew caught on it; it is shorter now, and its mouth wider.

**What the arms brought out.** Blocks crept out of the fingers at 3 mm a second and tilted, until the 100 g one caught the table as it landed. The engine was not working the grip out finely enough: it goes round the touches ten times a step, and with arms it now goes round 24 times (`World.passes`). With that, all the errands picked by hand passed, and two of the first four picked at random did not. The thumb landed at 30 mm/s, too hard for the guard, and lands at 10 now; and a firm thumb wedged a heavy block against the table, so the hand now lifts as it takes hold. Then wild orders from starts never tried before found two more. The guard did not watch what sticks out behind the palm, which went 4 mm below the level of the table. And a stopped arm was left leaning on a fingertip with 25 N, three times the limit, so that it stopped again as often as it was restarted; that is why it now draws back. The guard's limits were not changed for any of these, though a thumb on an arm has been allowed 2 N from the side from the start, twice a finger's, because it bears the push of both.

**What the minefields brought out.** The small fields picked by hand passed, and random ones then found three faults. A very faint reading came out below nought, which stood for "not searched yet", so a searched lane was never called clear. Two things hidden in one place pushed each other out of theirs. And in one field a piece of scrap was pressed with 9.2 N of the 5 allowed, and the guard stopped the robot. That one was in the physics engine: two blocks that met at close to 45 degrees could overlap with no touch found, and were then thrown apart. The blade digs at 45 degrees. An overlap now always gives a touch, and the engine's checks look at 20,000 pairs of blocks for it; 6 looks of the 40,000 missed one before.

**The films were mirror images** until 26 December 2026, low notes on the wrong side: the renderer's third axis runs the other way. The robot itself was right.

**Mistakes on the way.** The first version of that solver let a motor pull far harder than it can before cutting it back, which overflowed the engine when two fingers jammed; it now cuts back first. A fast finger could sweep into the side of a key, so the guard now slows it there. Two motors side by side struck each other when the little finger swung wide, so they are shorter. A held key was first pressed with 2.3 N when 1.5 was asked: aiming at a place below a key that grips the fingertip set the finger's two motors against each other. The knuckles were first so light that the engine's motors shook; the motors now sit behind them, as they would. And a joint pushed just past its range could never be started again, which a check of wild orders had been hiding: it was stopped nearly all the time it claimed to be running. A finger letting go was swept against the side of the next key with nearly 8 N, unnoticed until the guard could feel a push from the side; now it lifts clear first.

## What comes next

A skill is finished only when both the animated hands and the robot hands can do it (David, 25 December 2026).

| Order | Skill | What it needs that is not here |
|---|---|---|
| 1 | Ropes: tie, make fast, haul something heavy | A grip with the whole hand and its own limits; a rope that wraps and knots. A light line is hauled now |
| 2 | Cooking: a chef's knife, harder vegetables, peeling | A grip with the whole hand. A soft vegetable is sliced now |
| 3 | Construction work | Stronger arms, heavy loads, impact and vibration |
| - | Ball skills, in `keel-ball` | A faster arm, whose figures #1373 has; a palm that may be pressed on purpose; contact sensed within a millisecond |

## What it needs from the rest of Capstan

- **From Schooner (#1359):** its motion gate should replace this guard's limits and stop, so that there is one of them. It is a separate program from the player, as this guard cannot be.
- **From actors:** the player and guard as separate actors, bounded messages where the newest order replaces the last, a stop that goes ahead of everything waiting, a deadline each cycle, and no pause for collecting garbage in the guard. The guard already runs without actors.
- **From the physics engine:** friction by pair of materials. Contact force as a reading has since been written (`felt.cap`, #1358).

[Keel's Acceptable Use Policy](../keel-k7/ACCEPTABLE-USE.md) applies. The notes are from the first French edition as encoded by the Fryderyk Chopin Institute (CC BY 4.0), taken from #1312.
