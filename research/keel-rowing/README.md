# Keel rowing

Crews that row on the Yarra in Melbourne, past the seven boathouses on its south bank. A boat goes because legs, backs and arms pull on a handle, a blade slips a little in the water, and
the crew's own weight moves up and down the slide. Nothing sets her speed.

![An eight on the Yarra](images/eight.jpg)

- `lib/shell`: the boats and the rowing machine. `lib/seated`: a person's body sitting in one, from the catch to the finish. `lib/stroke`: the pull, the blades and the water, a thousandth of a second at a time.
- `lib/rowers`, `lib/kit`: sixteen invented people from Keel's shared bodies, a different one in every seat, in one-piece suits of our own colours. No club's name, crest, colours or rowers. Their builds are held to a national team's tape measurements
  (`programs/builds`, 47 heavyweights, <https://www.frontiersin.org/articles/10.3389/fspor.2023.1115336>): arms, thighs and calves come within 5 in 100, and the shared body's chest is still 15 to 27 in 100 too big round. No thickness of the lats was found, so ours are taken with the rest of the back; they stand out as the arms pull (keel-athletes `lib/swell`), by an amount set by eye.
  The suits are cut from each body (keel-athletes `lib/suit`, `SINGLET`), and take the relief of the back as stretched knit does, over what stands out and most of the way across what dips. In every place of the stroke skin and suit are asked how far
  off the body they are and brought back where they strayed (`lib/fitted`); `programs/fit_checks WHO` counts what is astray before and after, and still fails: on two men a tenth as many
  corners are off the body, but as many are drawn out as before, up to 12 in 100 more in half the poses, and more are crushed in creases. The longest thread, on one, came down from 68 mm to 59. `web/people.py` evens out most of what is left; armholes are still a little frayed close to.
  For the page (`web/people.py`) a suit's hems and straps are evened along themselves in every pose, and the folds inside a bent elbow or knee are laid even; a crease still shows there close up.
  They wear rowing shoes (`kind:4` in `keel-athletes`' `lib/shod`: a thin flat sole, two straps in place of laces) on a foot plate that hangs on two tubes from the boat's rails; the sizes of both, and how far apart the feet stand (closer in a single), are supposed.
- `lib/boathouses`, `lib/university`, `lib/yarra`, `lib/banks`, `lib/grammar`, `lib/mercantile`, `lib/melbourne`, `lib/richmond`, `lib/boats`, `lib/timbers`: what is drawn. `web/`: the page. `page.sh` makes it all; `check.sh` runs the measurements and the training.

## The water

`programs/splash_down` takes the force and slip that `lib/stroke` finds for the blade, and the boat's weight and speed, and gives them to the shared `keel-physics` `lib/splash`. Out of that come the drops thrown up going in and coming out, foam, the pair of
eddies a blade leaves, the heap in front of a blade and the hollow behind it (`u^2/2g`), drips on the way back, and each hull's waves at each rate. `web/water.js` puts each one where and when it happened and adds no waves of its own.

- Going in, our blades meet water that is still going past them, so they throw it towards the bow. That is the late, slow catch of a real crew, and part of the fault below that blades slip too little.
- Waves take 3 to 6 in 100 of the hulls' whole drag in our sums (`splash_down check`). Hudson gives about 12 for a four at 5.5 m/s (Row360, issue 9); ours is 5. Too small, and not tuned.
- Supposed: a boat's waves are for her mean speed, though she surges; how thick the film of water on a blade is and how fast it runs off; and in `lib/splash`, the shares of the energy that go to drops and to air, and how fast an eddy spreads.
- Drawn by eye: the pattern of the foam and the fine ridges round an eddy. Each drop drawn stands for several.

Behind the river `web/landmarks.py` puts the MCG (keel-sport, #1381), Hamer Hall and the Arts Centre spire (keel-twin's theatres, #1385) at their places on the map, with what can't be seen from the water left out. Southbank's riverside buildings are `research/keel-southbank` (#1425), and stand in place of 92 plain blocks.

## Held to published measurements

Sculls and pairs are given the rate, height, weight and power of the crews in Holt and others 2020 (34 to 38 strokes a minute, <https://pmc.ncbi.nlm.nih.gov/articles/PMC7739831/>), and everything else has to follow.
Ours is first, theirs in brackets. No published figure has been changed to suit us.

| | speed, m/s | rises and falls by, m/s | mean pull on a pin, N | most pull, N |
|---|---|---|---|---|
| single, man | 4.64 (4.61) | 2.42 (2.27) | **212 (261)** | **357 (497)** |
| single, woman | 4.21 (4.18) | 2.33 (2.14) | **151 (199)** | **282 (371)** |
| pair, men | 5.19 (4.97) | 2.62 (2.71) | 562 (503) | 940 (968) |
| pair, women | 4.52 (4.32) | 2.25 (2.30) | 419 (367) | 756 (694) |

Wrong still, and marked `NOT YET` by `check.sh`:

- Scullers pull 18 to 24 in 100 too gently, over a drive that is too long: 0.85 to 0.96 s.
- The hardest pull comes 0.13 to 0.16 s too early in three of the four boats.
- Boats are slowest 0.02 to 0.15 s later than they should be, most of all the woman's single.
- With one oar each they reach 39 to 42 degrees at the catch, where the pairs measured reached 48.8: further, and the near thigh goes into the chest. Sculling, they reach the 62 that was measured.
- On the machine (collegiate rowers, <https://pmc.ncbi.nlm.nih.gov/articles/PMC3761858/>) the most pull is about 12 in 100 too strong, the drive 9 to 17 in 100 too long.

Other sources: drag of each kind of boat, Kleshnev, <https://ojs.ub.uni-konstanz.de/cpa/article/view/4054/3753>; lift and drag of blades, Caplan and Gardner 2007, <https://ojs.ub.uni-konstanz.de/cpa/article/view/3132/2911>;
how the trunk leans, <https://pmc.ncbi.nlm.nih.gov/articles/PMC10376464/>; weights and boats, Buckmann and Harris 2014, <https://pmc.ncbi.nlm.nih.gov/articles/PMC4174551/>; the machine, <http://eodg.atm.ox.ac.uk/user/dudhia/rowing/physics/ergometer.html>.
Supposed: how strong a back and a shoulder are for a body's size, how the effort is spread through the drive, every height in a boat, and the machine's flywheel (0.1001 kg m2) and sprocket (14 mm).

## Training

Before racing they go on the rowing machine, then build a stroke from its end: arms only, arms and body, half slide, the whole of it. Every moment is asked of `lib/possible`, which knows
what a body cannot do. It found, and we put right: short rowers folded themselves further than knees and hips go, so the body now sets how far forward each can reach; a sculler's hands went
through each other where the handles cross, so the left goes over the right; a hand went into the belly at the finish.
Sculling and on the machine nothing is left. With one oar each the near thigh presses up to 41 mm into the chest at the catch, where 20 is allowed for flesh. `lib/limits` only notes these and mends none, because
a rower's bones are placed on the handle and not posed. The outside elbow comes out wide at the finish and the wrist bends to keep the hand on the handle, which cleared the belly. How far knees, hips, chest and elbows go was found by trying.
Going forward again the order is not the pull's: hands away, back over, and the knees last. Done in the pull's order the knees came up under the hands and pushed one up to 109 mm off the oar;
now no hand is moved, and no thigh meets a forearm. How soon the back is over is supposed.
Tried with one oar each: the near knee further out frees the chest and puts the thigh into the arm; more lean, or thighs further up, reaches further and presses harder.

Each cox can call through a headset or an old-fashioned megaphone strapped to the head, whichever the visitor picks (`web/calls.js`). A call comes 0.16 s before the blades go in and another as the hands go away, off the same stroke the boat is moved by.
Spoken aloud, once asked for, they are in the voice of the visitor's own device and sound the same through either: how each would change it is not worked out.

The page has the same drills, with a pause and square blades. The speed of each is worked out for that drill; the bodies in them are taken from the whole stroke, at the same place of the handle.

## The river

The river, trees, paths, other buildings and the city's towers are cut from Overture's open maps (16 December 2026). The boathouses' sizes come from there too, and what they look like from the City of Melbourne's
South Yarra Heritage Review (GML Heritage, 2024), volume 4, looked at and not copied. Each is made all the way round, from a photograph of each end, in a file of its own (`lib/university`, `lib/yarra`, `lib/banks`, `lib/grammar`, `lib/mercantile`, `lib/melbourne`, `lib/richmond`) that says at its head what was measured, what was read off photographs and what is guessed. Most of Richmond's river front is guessed: no photograph we may use shows it. Princes Bridge is the digital twins' own, from `research/keel-twin`.
The bends of the river are followed at a steady place to starboard of the middle, which is our choice and not the river's traffic code.

Getting away from rest is a guess, brought up to pace over four strokes. `web/test/water.js` rows all four boats for forty minutes and requires that no oar goes over a bank and no two boats touch.

The boats' lengths, breadths, spreads and oars are the builders' and the championships' (`lib/shell`). Everything on them that has no published size is ours: sections, decks, riggers, gates, tracks and seats.

Not made: getting in and out, carrying the boat down, oars that touch, wind, steering by the cox, and any sound but the cox's voice.
