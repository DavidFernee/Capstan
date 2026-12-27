# Keel sailing

Sailing, for Keel: boats moved only by what wind and water do to them, and the skills people need to sail them, from a one-person dinghy to a square-rigged bark. A tack begun too slowly fails. A gybe let slam can put the boat over. Nothing is played back from a recording.

```
Boat d=dinghy();d.wind_from(0,q_int(8));d.heading=-degrees(45);
Sailor s=sails_with(d,body,700);          // body: a shared Keel body (lib/person); 700 of 1000 skilled
s.goes(100);                              // a hundredth of a second later
s.tacks();                                // and s.gybes(), s.reads() says what they are at
Rig g=steers_dinghy(body,s.out,d.rudder,d.sails[0].turn).laid(body);      // where every limb is, for drawing them
```

Run `check.sh` after `make native`. It takes about four minutes on four cores.

## What is here

| File | What it does |
|---|---|
| `lib/foils` | What air does to a sail, and water to a keel, board or rudder, at any angle |
| `lib/boat` | A boat: sails, fins, hull drag, waves, heel, and lying flat on her side |
| `lib/fleet` | Three boats: a dinghy, a ten-metre keelboat, a bark. None is a maker's or class's design |
| `lib/sailor` | One person in the dinghy: steer, trim, hike, tack, gybe, get out of irons, capsize and right her |
| `lib/watch_on_deck` | A ship's hands: brace, full and by, tack, miss stays, wear, box-haul, heave to, set, reef and furl |
| `lib/crew_aboard` | Four people on the keelboat: winches, headsail, two reefs, spinnaker set, gybed and dropped, broach and recovery |
| `lib/errands` | The keelboat goes back for somebody overboard, picks up a mooring, or anchors and falls back on her chain |
| `lib/berths` | Where a body is at each job on deck and aloft, with hands on the rope, sail, wheel, winch or halyard |
| `lib/in_the_dinghy` | The same in the dinghy: steering, hiking, crossing on the knees under the boom, and standing on the board to right her |
| `lib/belaying` | A line on a belaying pin: the coil off, the locking turn off, three turns unwound, the line worked, three turns on and locked, the rope coiled and hung. Also the pin itself, turned with a rounded top and a shoulder wider than the hole in the board. Whole numbers and no body, so any ship can load it with `$BELAYS` |
| `lib/ratlines`, `lib/gaskets`, `lib/clips` | Going aloft: which hand and foot is where on the shrouds, along the foot rope to each gasket to cast off or make fast, and what each safety lanyard is clipped to. Taken over from Enterprize's crew (`research/keel-k7`), whole numbers, no body, for any ship |
| `lib/up_the_ratlines` | Somebody's body doing the first two |
| `lib/throwing`, `lib/at_the_throw` | A line coiled into one hand, half of it and the eye taken in the other, swung back and thrown to somebody who takes hold of whatever part comes to them. `throwing` is whole numbers and no body, so any ship can load it with `$THROWS`; `at_the_throw` puts a shared body at each end |
| `lib/bollard`, `lib/at_the_bollard` | The eye of a mooring line opened between two hands, lifted over the horn of a bollard and let fall round it, drawn tight as the ship takes the line in; and eased, picked up, lifted off and thrown clear. `bollard` is whole numbers and no body, for any ship, with `$MOORS` |
| `lib/ready_line`, `lib/at_the_ready` | The two jobs run together, one line all the way: led out and coiled down on deck, then taken up off that coil into the hand and thrown to somebody. Just as much is hauled in as the throw takes. Whole numbers and no body in the first, with `$READIES` |
| `lib/leading`, `lib/at_the_lead` | A mooring line got ready before she comes alongside: its eye put out through a hole in the bulwark, fetched back over the rail from outside, and the line hauled in after it and coiled down to throw. `leading` is whole numbers and no body, for any ship, with `$LEADS` |
| `lib/fendering`, `lib/at_the_fender` | A fender swung level, walked out foot first over the rail between two shrouds, tipped over the cap, let down hand under hand and clipped inside by its lanyard; and got in the same road backwards, its head drawn in first. `fendering` is whole numbers and no body, for any ship, with `$FENDS` |
| `lib/bitts`, `lib/at_the_bitts` | Her end of it: hauled in hand over hand, made fast on a pair of bitts with a round turn and figures of eight, one hand leading the rope round while the other keeps hold, then taken off turn by turn and paid out. `bitts` is whole numbers and no body, for any ship, with `$MOORS` |
| `lib/over_the_rail` | From the deck to there: up on the rail by a foothold, round the foremost shroud to its outer side, and on to the first two ratlines, a hand or a foot at a time |
| `lib/to_the_yard` | From the head of the shrouds on to the foot rope of a yard, over the jackstay, the same way |
| `lib/at_the_pin` | Somebody's body doing that |
| `lib/crossing` | Somebody leaves one job, walks over a leaning deck in the athletes' own steps, and takes hold of the next |
| `lib/drawn`, `lib/dinghy_drawn`, `lib/plain`, `programs/aboard`, `programs/crossing_look` | A plain boat and gear, and a plain figure, to look at the eight jobs and the walk between two of them |

Skill changes how late somebody notices, how fast their hands are and how well timed they are. Strength and weight come from the body. Rope comes in only as fast as the hands on it can pull against the load that is in the sail.

## How true it is

| | Here | Measured or published |
|---|---|---|
| Dinghy close hauled, course off the wind | 47 to 48 degrees | 40 to 51 taken as the range |
| Dinghy tack, change of course | 93 degrees | 69 to 91 |
| Dinghy tack, until four fifths of her speed is back | 5.75 s | 6.5 to 8.7 s for whole tacks: **ours is quicker than real** |
| Hiking, 1.80 m body, weight out from the middle | 0.97 m | 1.03 m, worked out from 713 N m measured on real sailors |
| Keelboat close hauled | 44 to 52 degrees, 6.6 to 6.9 knots | Range assumed, not measured |
| Bark, head off the wind | 67 to 68 degrees | About six points, 67.5 |
| People walking on a deck that leans 9 degrees | 1.29 m/s | 1.29 m/s; past that angle it is assumed |
| Bark tacking | 221 s from "ready about" | No measured time found |
| Bark's speed in force 2, 3 and 4 | 2.5, 4.2 and 6.1 knots | Beaufort's own: 1 to 2, 3 to 4, 5 to 6 |
| Keelboat back beside somebody overboard, 4 to 14 m/s | 60 to 88 s, one of twelve tries missing the first time and taking 144 s | Within four minutes in 155 of 179 tries under sail |
| How fast she comes up to them | 2.0 to 2.5 knots | 1 to 3 knots |

Every job is also held to the shared bodies' own limits (`research/keel-athletes/lib/limits.cap`) by `programs/able`: no joint more than 3 degrees past where a body stops, and no part of anybody more than 10 mm past what flesh gives in another part.

`programs/berth_checks` holds three bodies (1.64 m, 1.80 m, 1.92 m) to every job: hands and feet land where they belong, and no joint goes past its limit. `programs/pin_checks` holds the same three to `belaying`: hands on the rope all the time, and the rope through nobody. `programs/ratline_checks` and `programs/yard_checks` hold them to going aloft: three of hands and feet fast at every moment on the ratlines, knees outside them; `programs/rail_checks` to getting there over the rail, with no shroud and no wood through anybody, and from the shrouds on to a yard; on the yard, one foot moving at a time on the foot rope, the yard under the belly and not through it, and a clip fast from the deck and back. `programs/seat_checks` holds them to sinking no more than 25 mm into the dinghy (15 mm at worst). The boom goes over their heads. `programs/throw_checks` has the three throw a line to one another over a rail and 6 m of water. `programs/bollard_checks` has each put an eye over a bollard and lift it off, with rope and body clear of the iron. `programs/bitts_checks` has each make a line fast and cast it off, with a hand always on it, nobody and no rope through the posts, and each crossing lying on the last. `programs/fender_checks` has each put a fender out and get it in: its weight in a hand or on the ring all the time, let down and not dropped, and clear of cap, shrouds and body. `programs/lead_checks` has each lead a line out and in: through the hole and over the cap and through no wood and nobody, and as long at the end as it was. `programs/ready_checks` has each lead a line in and throw it 6 m, and holds the line, the hands and the feet to not jumping where one job runs into the next.

## What is not known, or not done

- **Box-hauling** now follows the manuals (Smyth's word-book, *Under Square Sail*): yards aback, helm shifted as she gathers sternway. In 5 m/s it takes 159 m to leeward against 219 m for wearing. In 8 m/s the luff carried her right through the wind, which is a lucky tack and not a box-haul. In 11 m/s and more it takes more room than wearing, because she drifts while she is stopped. No measured figure was found to hold that against.
- The keelboat's expected speeds and angles are assumed. So are the bark's drag and windage, set so that her speeds agree with Beaufort's table.
- A cloth's shape is not worked out here. A sail is one angle and one push; `research/keel-materials` has cloth that fills and flogs.
- `belaying` follows the account of somebody who sails in a square-rigger. How long each step takes, the size of the coil and the half turns that begin and lock the three are by eye. The turns on the pin are drawn tight round it, the board and each other, once for each ship; everywhere else the rope is moved to where it goes, not simulated: it neither swings nor kinks, and a coil let fall keeps its shape. It is right-handed, and one person hauls.
- `throwing`: once it leaves the hand nobody places the line. It falls, does not stretch, pulls what is left out of the other hand, slides over the rail and lands where it lands (keel-k7 `physics/bight`), and the thrower finds the easiest speed and angle that bring the eye to the catcher's chest. A throw of 6 m takes 8.6 to 8.8 m/s; one of 12 m falls short. Coiling first, then taking half the coil and the eye in the other hand and tossing them, is the account of somebody who sails. The size of a turn, how long it takes to coil, the fastest an arm can throw (11 m/s) and how a line slides on wood are guesses. Nobody misses a catch that comes within half a metre of the chest, and the line has no wind on it.
- `bollard`: the hands are moved and the ship takes in or pays out the line; the rope does the rest. How big the bollard and the eye are, how long each part takes, and lifting the end nearest the hands over from the ship's side are ours, not anybody's account. The strain is only as much as draws the line nearly straight: how hard it pulls is not worked out.
- `bitts`: the rope is laid along a path round the posts, not simulated, and lies up to 3 mm into the iron where it is drawn tight. How many figures of eight, how long it takes, and the size and height of the posts are guesses. One person takes in the slack by hand: a loaded line needs a stopper, or a turn kept on while it is eased, and neither is here. It is no guide to handling a line under load.
- `ready_line`: they coil it into the hand standing where they will throw, a step back from the rail, which is our choice, as is the size of the step. A throw that falls short for want of line is tried with a turn or two more. Whoever gets it ready is the one who throws it.
- `leading`: that the line goes out through its eye, round the outside and lies ready coiled is the account of somebody who sails in a square-rigger. Which hand does what, the size of the hole and the rail, and the times are guesses. The line is laid, not simulated, stands out stiffly for an arm's length, and the eye lies at the bottom of the coil, so whoever throws it coils it into the hand first, as `throwing` does.
- `fendering`: getting it in (hauled up clear of the side, the head drawn in and down so that it tips across the cap, slid in, stood down) follows somebody who sails in a square-rigger; going out is the same backwards. The fender is moved and not simulated, and does not swing on its lanyard. The size of the fender and the rail, the ring inside the rail and the times are guesses, and one person does it alone, on a deck that holds still.
- Aloft, `to_the_yard` suits a yard that hangs within reach of the shrouds; Enterprize's crew (`research/keel-k7`) hold the trestletrees on the way to one that hangs further off. The ropes do not give under anybody's weight here. How high a hand reaches is by eye. None of it is a guide to working aloft.
- `crossing` walks a flat deck that leans and holds still. Nobody staggers as she rolls, puts out a hand, or steps up out of a cockpit, so the keelboat's four do not walk yet. The bark waits for her hands to walk from one mast's braces to the next, 8 s for 11 m, but each of the forty is not followed by name. `berths` has no job on a bowsprit.
- Man overboard, moorings and anchoring work from 4 to 14 m/s. Above that the keelboat, with two reefs and her whole jib, misses again and again: there is no storm sail and no engine here. Nobody is lifted back aboard yet, and somebody in the water stays where they fell instead of drifting.
- The chain's weight, what the anchor holds (4,000 N, then it drags), the snubber's stretch and a boathook's reach are assumed.
- Enterprize's own mooring lines are in `research/keel-k7`.
- The pictures use a plain figure. Finished people are the athletes' library's (`borne_of`), and take minutes each to make.

## Where the figures come from

- Wang and others on walking aboard a moving ship, researchonline.ljmu.ac.uk/id/eprint/15086.
- US Sailing's 2005 Crew Overboard Symposium, final report: the figure of eight, how long the tries took and how fast to come up. Practical Sailor on the loads in anchor rodes, for the size of the pull.
- A. H. Day, *Performance prediction for sailing dinghies* (2017), strathprints.strath.ac.uk/59980: sail lift and drag, and how a dinghy is modelled.
- J. Taylor (2016), eprints.soton.ac.uk/400462: hiking moments and righting.
- *Applied Sciences* 15(15), 8629 (2025): tacks measured on the water.
- Beaufort's scale as printed in 1838, fatbadgers.co.uk/beaufort.htm: canvas and knots for a ship in each wind.
- Smyth on box-hauling, wehd.com/11/Box-haul.html; *Under Square Sail: a Manual*, boatregister.net; Falconer's dictionary, 1789, on when it is done.
- Willis (2003), ancientportsantiques.com: how square-riggers sailed to windward.
- R. H. Dana on tacking the *Alert*, pdavis.nl/Dana.htm; Bark Europa's logbook on changing tack, barkeuropa.com; Sail Training International's square-rig masterclass; B. Beuse on heaving to.
- sea.museum and the Captain Cook Society on the *Endeavour* replica: her size, and all hands taking twenty minutes to wear in a strong wind.
- Pierson and Moskowitz: how high a sea a wind raises.
