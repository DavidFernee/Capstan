# Keel 1940: the aircraft of the Battle of Britain

Eight types as digital twins, written in Capstan: Spitfire I, Hurricane I, Bf 109 E, Bf 110 C, He 111 H, Do 17 Z,
Ju 88 A and Ju 87 B. Each is one set of figures that is drawn, weighed and flown. David asked for them on
26 December 2026, "as accurately as possible", with their weapons and the way they flew.

What may and may not be here is in [SCOPE.md](SCOPE.md). Where every figure comes from, and which are guesses, is in
[SOURCES.md](SOURCES.md).

## How the physics works

1. **On paper** (`lib/performance.cap`). Each type is given its published weight, wing, engine power and **one** published
   speed. Its drag is whatever makes that one speed come out. Every other speed, climb, ceiling and turning circle is then a
   prediction, compared with the 1940 figure.
2. **In the air** (`lib/airborne.cap`). The wing, tail and fin are cut into strips, and each strip meets the air at its own
   speed and angle, 240 times a second. Nothing about handling is written down. Rolling dies away because the falling wing
   meets the air from below, a wing drops because it stalls first, the propeller twists her and its wash hits her tail.
3. **At the controls** (`lib/pilot.cap`). A pilot has only a stick, a rudder and a throttle, and one arm's strength. An
   aircraft that cannot do what is asked does not do it.

On top of that: guns and bombs as weights that fly through the air (`lib/ordnance.cap`), gunners who fire back where their mounts and
their own tail let them (`lib/gunners.cap`), formations in which each man steers
for his own place (`lib/patterns.cap`), and an RAF Attack No. 1, a Ju 87's dive and a pushover (`lib/combat.cap`). A man can go over the
side and come down by parachute (`lib/bail_out.cap`, below).

## How close it comes

`programs/report.cap` prints every comparison. In short, with one speed fitted for each type:

| | Within | Worst |
|---|---|---|
| Spitfire and Hurricane level speeds, sea level to 30,000 ft (10 figures) | 3.4% | Spitfire at 30,000 ft |
| Spitfire and Hurricane climb, 2,000 to 30,000 ft (12 figures) | 15% | Spitfire at 30,000 ft, too slow; within 8% up to 25,000 ft |
| Bf 109 E times to height | 8% | |
| Ceilings, all eight | 9% | Ju 88 A |
| Turning circle at 12,000 ft | 21% | Spitfire: 256 m against the RAE's 212 m |
| Bf 110 C climb | | 21% too good |
| Ju 87 B time to 4,000 m | | 28% too quick |

Flown, a Spitfire takes 19.5 seconds to go round at 12,000 ft (the RAE worked out 19) and a Bf 109 E 22 (25). A Ju 87 with
her brakes out dives at 535 km/h (500 to 600 is published). A Merlin with its float carburettor cuts out when pushed over, and
a Daimler-Benz does not. At 400 mph a Spitfire takes 4.3 seconds to roll to 45 degrees and a Bf 109 E 4.5; the RAE's pilots needed
about 4 in either.

**What is known to be wrong**

- The size of the Ju 87's dive brakes was chosen to give the published diving speed, so that speed is not a prediction.
- The Spitfire climbs 15% too slowly at 30,000 ft, and the Hurricane 7% too slowly.
- The Bf 110, He 111, Do 17, Ju 88 and Ju 87 have only one to three published figures each to be held against, some from
  secondary sources that disagree. Treat them as less certain than the three single-seat fighters.
- Bombers fly straight on. Their gunners shoot back, but how well a man held such a gun is a guess. A hit is counted by the part it strikes; only an engine
  or a fighter's pilot loses anything.
- No wind, gusts, wheels on the ground, flaps, or flight on one engine.

## What they look like

Wing, tail and fin are drawn from the same rows of numbers that are flown, so their area and span are the published ones.
Bodies, engines, glass and fins were corrected against photographs and outline drawings, read off by eye to about 10 cm, and
the bombers' wings were moved to where those show them; [SOURCES.md](SOURCES.md) lists them. Some show later marks. The
camouflage is in the manner of the time and not one aircraft's; unit letters are invented; the swastika is left off. Joints, rivets, doors, soot and worn paint are laid on by `lib/skin.cap`: the main joints
were read off the same pictures, how dirty she is is supposed.

**The crews** are six invented young men, two of them shared between bombers, nobody's likeness. Their bodies, faces, hair and hands are Keel's shared
ones, not copies: `crew/make.sh` seats them, dresses them in uniforms hung by `research/keel-cloth` and writes each to a table, so running it again
takes in whatever has since improved. `lib/aircrew.cap` reads a table and makes the flying kit over it. The tables are 13 MB each, too large for GitHub;
without them simple stand-ins are drawn. `programs/crew_checks.cap` finds nobody touching the glass, the skin, a wall or another man in any of the eight.

**Hoods open** as the real ones did: back along rails on the Spitfire, Hurricane and Ju 87, over to starboard on hinges on the Bf 109, up on hinges on the
Bf 110. On the Do 17 and Ju 88 the back of the roof goes. The He 111 pilot's own sliding panel is not drawn, so hers does not open.

## Leaving by parachute

A man goes over the side with her speed, the air takes it off him, he falls, the canopy fills, and he comes down with the wind. Nothing says beforehand
whether he misses the tail: that comes from where the tail is.

| | Model | Published |
|---|---|---|
| Falling, 93 kg with his pack | 63.5 m/s | 63.2 (NACA Technical Note 1315) |
| Under a 24 ft silk canopy, 300 lb | 7.9 m/s | 7.5 (the same) |
| Under it, 93 kg | 6.5 m/s | 4.9 (the makers' claim, 1930) |
| Time to open | 0.8 s from the ring, falling at full speed | 1.6 (the makers, 1930) |

From a Spitfire, the middle of him passes 2.6 m from her tail at 120 mph, 1.4 m at 180, 0.6 m at 240, and he hits it by 360. The Hurricane's
handbook told pilots the same: slow down first.

![A Hurricane's pilot every tenth of a second, at 180 mph](images/leaving.jpg)

**Not right yet:** how hard he pushes off is supposed, and only going over the side is modelled, though bombers' crews mostly left by hatches. Nobody
steers, tumbles or lands. Daylight does not come through the silk, so the canopy's inside is too dark.

![The Spitfire](images/spitfire.jpg)

## Running it

```sh
make native
research/keel-1940/check.sh                      # builds everything and runs the checks
research/keel-1940/build/report                  # the model beside the published figures
research/keel-1940/build/portrait 0 64 0 1280    # a picture: type 0 to 7, samples, view 0 to 6, width
research/keel-1940/crew/make.sh PEOPLE CLOTH        # the crews: about an hour; its first lines say how
(cd research/keel-1940/build/crew && ../portrait 0 64 6 1280 1000)     # into the cockpit, hood open
(cd research/keel-1940/build/crew && ../leaving 1 64 1 180)            # falling past the tail at 180 mph
research/keel-1940/build/battle_film 0 899 1 8 960   # a 36 second film, frame by frame
```
