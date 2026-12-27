# Where the strengths come from

Openly published civil tests only. `programs/strength_trials.cap` repeats each of these and says how far out it is; a miss that is written down here may not get worse.

"Set from it" means that a strength was chosen so that this test comes out right, so it proves nothing. "Not set from it" is a real comparison.

| Test | Tested | Here | |
|---|---|---|---|
| 0.42 mm corrugated steel, 4 kg of 100 by 50 mm timber, goes through [1] | 25 to 29 m/s | 27.2 | set from it |
| 57 mm of plywood, 6.8 kg of 2 by 4 timber [2] | 26.4 to 27.3 m/s | 26.8 | set from it |
| 3.2 mm glass, 2.1 kg of 2 by 4 timber [3] | 10.2 to 11.1 N s | 10.6 | set from it |
| 6 mm glass, soft 50 kg body [4] | 3.0 to 4.9 m/s | 3.6 | set from it |
| Concrete roof tile, ice balls [5] | 11 to 26 J | 20 | set from it |
| 0.61 mm steel, 4.1 kg timber [2] | held at 16.5 m/s | 29.9 | within |
| 0.46 mm steel, 4.1 kg timber [2] | held at 16.5 m/s | 25.9 | within |
| 76 mm of plywood, 6.8 kg [2] | held at 31.7 m/s | 35.7 | within |
| 150 mm of concrete, 6.8 kg [2] | held at 45.8 m/s | holds | within |
| 0.61 mm steel, 6.8 kg timber [2] | 23.5 to 25.8 m/s | 23.1 | out by 1% |
| 90 mm brick, 6.8 kg timber [2, 6] | 21.0 to 31.0 m/s | 19.2 | out by 8% |
| 38 mm of plywood, 4.1 kg timber [2] | 18.3 to 19.7 m/s | 23.1 | out by 17% |
| 840 kg car into two sign posts at 9.0 m/s, speed lost [7] | 4.4 m/s | 3.5 | out by 20% |
| The same at 26.2 m/s [7] | 2.3 m/s | 3.1 | out by 33% |
| How far that car's front was pushed in, at 26.2 m/s [7] | 18.5 cm | 19.6 | out by 6% |

So of ten real comparisons four are within the tested range and six are out. The four within are all "it held", which is the easier kind to get right.

The sign post test is set up as the real one was: a car on wheels, posts 1.07 m apart with as much wood in them. It leaves out the holes that weakened them and the loose sand they
stood in. Until 26 December it was set up wrongly, with the posts 0.6 m apart and a car that dragged along the ground, and was out by 37% and 27%. The car takes the project's one crush law
(`research/keel-physics/lib/clash.cap`), and none of it was set from this test. In one brick test there was plywood behind the brick.

Since 26 December 2026 the cars' own crush law (`keel-physics/lib/clash.cap`) lets a front go in 1.39 times as far as the dent it keeps, by a fit to wall tests of cars from 2004 on.
Tried here, it makes the sign posts worse: 74%, 54% and 21% out, against 20%, 33% and 6%. A softer front takes more work to press hard enough to break a post. So fronts that meet
buildings keep the older form, with the same figures. The test car is older than 2004, so this does not say the newer form is wrong for newer cars against walls.

## A concrete pillar

`lib/pillar.cap` has its strengths from published building codes, not from tests: shear and cracking from ACI 318-19, a blow near the foot from Eurocode 2, 1.3 times as much because it is quick
from [Collapse of Reinforced Concrete Column by Vehicle Impact](https://www.sciencedirect.com/science/article/pii/S1093968726014970). None was fitted. Compared in `programs/pillar_checks.cap`:

| Test | Found | Here |
|---|---|---|
| Four round columns 330 mm thick, a hard 1,582 kg cart at 4.5 m/s, 400 mm up ([Materials 16, 2425](https://www.mdpi.com/1996-1944/16/6/2425)) | all cut through aslant | all four |
| Slender square columns 120, 150 and 180 mm thick, carts of 1.2 t and more at 0.3 to 1.3 m/s, 1.2 m up ([Buildings 12, 669](https://mdpi.com/2075-5309/12/5/669/htm)) | cracked across; two of thirteen failed, by crushing at the foot | cracked across, all three sizes; the two failures are not foreseen |

Those are easy cases: far past the limit, or far below it. No published test of a car against a pillar with its damage described was found, so how much a car breaks off is a GUESS built on the codes.

Standing in a World (`lib/upright.cap`) it adds these GUESSES: the bars at its foot bend half a radian before they part, a car's or truck's hard part is 24 to 48 hundredths of the way up its front, and
a pillar struck higher than two and a half times its depth bends and is not cut. It stands alone with nothing on top; one that carries a floor is held at its head and would stand better.

## Guesses

- How strongly panels, posts and rafters are fixed together, how far a fixing stretches, and that it bears five times as much pressed as pulled.
- The light aircraft: what folds its engine mount and tears its engine, tailplane, fin and legs off, what bends a wing back (52 kN m), how the front of its cabin stiffens, how it weighs part by part, and
  how fast fuel leaves a torn wing. `lib/craft.cap` marks each. What is not guessed is below.
- Brick and concrete at the edge of a hole. The fall of a brick wall is only worked out: a wall goes over if the blow sets it moving faster than its weight can bring it back.
- The sizes of bays, posts and roofs, and the weights and crushing forces of the car, truck and aircraft.

No published figure was found for a car, a truck or a wrecking ball against a masonry wall that could be compared fairly.

## Sources

1. Cyclone Testing Station, James Cook University, [Technical Report 59](https://www.jcu.edu.au/cyclone-testing-station/reports/Technical-Report-59-Response-of-Metal-Cladding-Systems-to-Windborne-Debris-Impact.pdf)
2. Texas Tech University for NIST, [debris impact report](https://www.depts.ttu.edu/nwi/research/DebrisImpact/Reports/TTU_Final_NIST_Report_numbered.pdf)
3. HUD, [Wind-borne debris impact](https://www.huduser.gov/Publications/pdf/wind_borne.pdf)
4. [50 kg pendulum on float glass](https://www.matec-conferences.org/articles/matecconf/pdf/2021/21/matecconf_edes2021_00007.pdf), MATEC Web of Conferences, 2021
5. Hail on roof tiles: [AMS paper 81093](https://studio.m-anage.com/ams/pdfpapers/81093.pdf), [Flüeler](https://iibec.org/wp-content/uploads/2009-09-Flueler.pdf)
6. [Debris impact testing of brick veneer](https://images.greenbuildingadvisor.com/app/uploads/2012/03/25025447/TT%20Debris%20Impact%20Testing.pdf)
7. FHWA, [car into timber sign posts](https://rosap.ntl.bts.gov/view/dot/991/dot_991_DS1.pdf)

## The light aircraft

From NASA's crash tests of three light aircraft of 2015 (NASA/TM-2015-218987; the short paper is https://ntrs.nasa.gov/citations/20160006503). Only figures that NASA
published are used, and no maker's.

| What | Theirs | Used for |
| --- | --- | --- |
| Test 1, concrete, 18.3 m/s forward, 7.0 m/s down, level | main legs unhurt, nose leg partly off, 4.1 g (engine) to 5.9 g (tail) | the spring of the main legs, by the time it takes |
| Test 2, soil, 20.9 and 8.7 m/s, nose down 12 degrees | nose leg off, left wing off, tail cone buckled behind the cabin floor, over on its back; 18.6 g forward and 23.2 g up at the pilot's floor | what crushes the cabin's front (110 kN a metre) and floor (48 kN a square metre); what bends the tail cone; what folds the nose leg |
| Test 3, soil, 17.3 and 7.2 m/s, nose up 8 degrees | tail broken at the same frame, held by a patch of skin; over on its back; 22 g at the engine | what bends the tail cone (12 kN m); that the engine stays on |

What came out, by `programs/craft_checks.cap`: the nose leg, tail cone, engine and main legs go as theirs did in all three. Test 1 throws our cabin upwards at 7.1 g at
most, 42% over theirs. In test 2 ours feels 15.8 g forward and 12.7 g up, 15% and 45% under theirs, keeps both wings, and does not turn over; nor does it in test 3. Our
ground is hard and flat, and theirs dug in. No published test of a light aircraft against a building was found, so how these crashes go is not checked against anything.

A wing may be bent up or down by 80 kN m: 5.7 times the weight, the least that such an aircraft must bear by its rules (FAR 23: 3.8, and half as much again).
