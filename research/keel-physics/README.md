# Keel physics

**Status:** experimental prototype, stage 5 of 6, stacked on #1250. Not a supported contract. Not for engineering, safety or operational use.

A physics engine for Keel, all of it Capstan, in whole numbers: no C, JavaScript, shader or outside library. The same input gives the same result, bit for bit. **Stage 1** is rigid bodies: mass, inertia, attitude, pushes and twists, a fixed step, sloping ground, and pins. **Stage 2** is touching: balls, blocks, pills (capsules), drums and any solid without hollows, against each other, slopes and hills; friction, bounce and rolling resistance; stacks that stand; heaps that go to sleep.

![A brick wall just after a ball has gone through it](images/wall.jpg)

*81 blocks and a 20 kg ball, half a second after they were let go. Every block is where the engine put it.*

![A ball, a cylinder and two blocks on a 20 degree slope](images/slope.jpg)

*Drawn by #1222's light-following renderer. The bodies are where the engine put them; the ramp and room are scenery.*

## Use it

```
World w=world(240);                                  // steps a second; 9.80665 m/s2 downwards
w.slope(turn_of(20,1),si(6,10));                     // 20 degrees, friction 0.6
Rigid b=solid_ball(si(1,1),si(1,10));                // 1 kg, 0.1 m in radius
b.put(0,si(2,10),0);  int i=w.add(b);
w.load();  w.run(720);                               // three seconds; allocates nothing
println($"{f_to(w.bodies[i].x(),1000)} mm");

b.bounce=si(8,10);  b.grip=si(5,10);  b.roll=si(2,1000);      // bounce and friction, 0 to 1; rolling resistance, metres
w.land(hills);  w.rest=true;                         // ground from heights on a grid; let still heaps sleep
```

On a slope or a hill the ground's friction decides. Between two bodies it is the smaller of the two, and so is the bounce.

`turn_of` is in `programs/trials.cap`. Everything is in SI units: `si(3,10)` is 0.3 metres, kilograms, seconds, newtons or radians, whichever the quantity takes.

| File | What it has |
|---|---|
| `lib/number` | The engine's number, 1/2^26 of a unit; its range; what may be multiplied by what |
| `lib/solid` | Flat-faced solids; the tightest one round a cloud of points |
| `lib/body` | `solid_ball`, `solid_block`, `solid_drum`, `solid_pill`, `solid_hull`; place, speed, spin; how a free body turns |
| `lib/contact` | Where two bodies touch; hills |
| `lib/solve` | The blows that hold them apart |
| `lib/water` | `swell`, `box_skin`, `ball_skin`: waves, and what water does to a closed skin |
| `lib/air` | `air`, `on_ball`, `feather`: drag and wind |
| `lib/hulled`, `lib/passage` | A skin from #1219's hull lines; the Enterprize under way |
| `lib/running_sea`, `lib/lookout` | The moving sea to look at, and #1228's quick renderer with waves that have height |
| `lib/world` | Slopes, hills, pins, who is near whom, bounces, sleep, the step, energy and checksum |
| `lib/spread`, `programs/spread_checks` | Sails and clothes kept clear of what they hang near |
| `lib/propeller`, `lib/footfall`, `lib/room`, `lib/thunder`, `lib/wheels` | Aircraft, tyres, boots and stones, echoes and thunder, worked out from what makes them ([SOUND.md](SOUND.md)) |
| `lib/orchestra`, `programs/rows_sound`, `programs/orchestra_checks` | A violin and its bigger sisters, a clarinet and a hall, played live from what the hands, lips and lungs do ([SOUND.md](SOUND.md#a-violin-a-clarinet-and-the-hall-they-play-in)); `check_orchestra.sh` |
| `lib/orchestra/piano`, `programs/piano_sound`, `programs/piano_checks` | A grand piano and an upright, with both pedals ([SOUND.md](SOUND.md#a-piano)); `check_piano.sh` |
| `lib/whistle`, `programs/whistle_sound`, `programs/whistle_checks` | An umpire's whistle, with a pea and without, blown by a player's lungs ([SOUND.md](SOUND.md#an-umpires-whistle)); `check_whistle.sh` |
| `lib/church`, `programs/echoes` | The echo of a cathedral, from its plan and materials ([SOUND.md](SOUND.md#the-echo-of-a-cathedral)); `check_church.sh` |
| `lib/apart`, `programs/apart_checks` | Nothing goes through anything, for games that do not use the engine; `check_apart.sh` |
| `lib/crew`, `programs/clear_checks` | A person of many pieces stopped as one; that nothing goes through anything |
| `lib/pileup`, `programs/pileup_trials`, `programs/pileup_checks` | Whole trains into one another, into a car or the buffers, live ([CRASH.md](CRASH.md#whole-trains-live)); `check_pileup.sh` |
| `lib/dummy`, `programs/dummy_trials` | A crash test dummy struck by a tram, for safety research only, not for games ([CRASH.md](CRASH.md#a-crash-test-dummy-and-a-tram)) |
| `lib/folds`, `programs/fold_trials` | The accurate mode: a thin steel tube folding, worked out beforehand ([CRASH.md](CRASH.md)); `check_folds.sh` |
| `lib/show` | Drawing. The engine does not use it |
| `programs/` | Checks, timing, scenes, film and stills |
| `VEHICLES.md` | The interface proposed for stage 4, for comment |

## Checked

After `make native`: `research/keel-physics/check.sh`, about four minutes. 173 checks. For anything with a formula the tolerance, 100 parts in a million (ppm) at 240 steps a second, was fixed before the first run.

### Stage 1

| What | Error against theory |
|---|---|
| Free fall for 3 s; range of a 30 m/s shot at 30, 45 and 60 degrees | under 1 ppm |
| Period of a 1 m pendulum let go at 5, 30, 90 and 150 degrees (exact elliptic formula) | -7, -10, -24, -28 ppm |
| The same at 60 and 120 steps a second | -388 and -97 ppm: a quarter for half the step, as the method should give |
| Double pendulum of rods, its slow and quick small swings | -5 and -26 ppm |
| Steepest slope a block stays on, friction 0.1 to 0.7 | low by 0.00003 to 0.0006 degrees |
| Block sliding on 30 degrees, friction 0.3 | 4 ppm |
| Ball and cylinder rolling (5/7 and 2/3 of g sin) | under 1 ppm |
| Ball too steep to grip: speed, and spin gained | 1 and -2 ppm |
| Spinning drum's axis after 10 s of free precession | 2 millionths of a radian |
| Brick tumbling end for end for ten minutes | angular momentum the same to the last bit; energy strays 6 ppm and does not drift |
| Pendulum swinging for an hour | energy strays 64 ppm of m g l, no more in the last minute than the first |
| Block that should stay on a slope, one minute | does not move |
| 4 g marble and 60 tonne roller in one world | -1 and 1 ppm |
| 10 g pinned to 10 tonnes, spinning a minute | momentum changes by 0.00017 kg m/s |
| Same scene twice, 5,000 steps | same checksum |
| Native and C compiler back ends | the same output for every check, tried once by hand |
| 200 steps and 20,000 steps | the same number of bytes allocated |
| 3,000 m/s, past the engine's range | the program stops with an overflow report; it does not wrap |

### Stage 2

| What | Result |
|---|---|
| Two balls head on, bounce 0, 0.5 and 1: speeds after | under 1 ppm; momentum to 2 of its last place |
| Glancing blow between equal perfect balls | they part at a right angle |
| Ball dropped 1 m, bounce 0.8: heights of bounces 1, 3 and 6 | under 1 ppm |
| Perfect ball bouncing for ten minutes, 664 bounces | energy changes by 1 ppm |
| Newton's cradle, one, two and three let go | the same number swing out, to the height they were lifted, and the rest stay |
| Block on a tilted block, friction 0.5 | slips 0.0001 degrees early |
| Pill rolling; ball rolling and block sliding down a hillside of triangles | -1, 1 and 4 ppm |
| Ball slowed by rolling resistance | -50 ppm |
| **Ten boxes standing for a minute** | sideways 4 millionths of a metre, down 66; asleep, 0 sideways |
| Ten boxes set down carelessly, each turned from the last | still standing after a minute |
| 100 kg on 1 kg for a minute | sinks 0.2 mm |
| 20 mm ball at 100 m/s against a 10 mm plate | does not pass through |
| 300 mixed bodies packed close | the grid finds the same meetings as looking at all 44,850 pairs |
| 60 mixed bodies colliding in space, some 2,100 bounces | momentum unchanged; angular momentum changes by 0.014 kg m2/s |
| 100 mixed bodies dropped in a heap | rises in energy caused by blows add up to about a hundred-thousandth of the energy lost; the same to the last bit when run again |

Three of these checks were changed after their first run. The cradle's allowance is now 2 mJ for each ball let go, not in all. The struck tower is judged by its fourth box coming down, not by its moving sideways. And "energy never rises" was wrong as first written: the largest rise in one step was 1.1 mJ where 1 was allowed (1.2 mJ now). Most of that was bodies being eased out of others they had sunk into, which gives back height wrongly lost; it is now counted by itself (`eased`), and what blows add is held to a ten-thousandth of the loss.

### Stage 3: joints, springs, motors and stops

    Joint j=w.hinge(a,b,x,y,z,ax,ay,az);  j.limits(lo,hi);  j.motor(speed,force);  j.spring(stiffness,damping,rest);
    w.slider(...)  w.weld(...)  w.ball(...).cone(angle)  w.strut(a,b,...,stiffness,damping)

`lib/joint.cap` gives the units. `joint_checks.cap` holds the checks; their tolerances were set before the first run.

| | Got | Theory | Out by |
|---|---|---|---|
| rod on a hinge, let go from level: period | 1.936024 s | 1.936081 s | 29 millionths |
| block on a rail at 30 degrees, 2 s | 9.806653 m | 9.806650 m | 0.3 millionths |
| 2 kg on 200 N/m: period | 0.628273 s | 0.628319 s | 72 millionths |
| the same, damped at a tenth of critical: logarithmic decrement | 0.631384 | 0.631484 | 158 millionths |
| damped weight on a strut hangs at | 24.517 mm | 24.517 mm | under 1 millionth |
| motor of 2 N m on 0.2 kg m2 for 3 s | 29.99993 rad/s | 30 rad/s | 2 millionths |
| gyroscope going round, 10 s | 19.6134 rad | 19.6133 rad | 62 millionths of a radian |
| quarter of a car on its springs: period | 0.807537 s | 0.807539 s | 3 millionths |

![A gyroscope, and a quarter of a car with and without a damper](images/joints.jpg)

Also: 9.90 N m holds up a rod that needs 9.81 and 9.72 N m does not; a rod falling on to a stop goes no further than the stop; five blocks welded out from a wall drop nought micrometres in ten seconds; two rods hinged and flung spinning keep their momentum to a millionth for 30 s; the same chain dropped twice agrees to the last bit; and the step allocates nothing.

**What went wrong on the way.** At first each joint was solved by itself, in turn. A row of three or more welded blocks then shook itself to pieces, however many times round. A tree of joints is now solved whole, from its tips to its root. The damper was first applied out of step with gravity, and a damped weight hung 4% too high; it now works after every push in the first half step and before every push in the second. No tolerance was changed.

**Still crude**

- Joints that close a ring are not part of the tree: they are taken in turn with it, and will give a little under load.
- A motor, a stop or a spring in the middle of a long chain feels only its own two bodies at first, and settles over the ten times round.
- Bodies joined to each other do not touch each other.
- Joints have no friction, play or strength: nothing breaks at a joint yet.
- A spring swinging faster than about a fifth of the steps is not refused.
- Every size, mass, stiffness and damping in the rig is assumed.

### Stage 4: ground vehicles

    Vehicle v=vehicle(w,hull);  int i=v.wheel(x,y,z,tyre(radius,width,kg),stiffness,damping,up,down,STEERS|DRIVEN|BRAKED);
    v.engine(watts,newtons);  v.brakes(newton_metres);  v.track(first,last,kg);  v.settle();  w.load();
    v.drive(share);  v.steer(angle);  v.brake(share);  v.skid(share);  v.act();  w.step();

Each wheel is two bodies on stage 3's joints: a hub on a spring and damper, and a wheel that turns on it. The tyre is the brush model (Fromm; Pacejka, *Tyre and Vehicle Dynamics*, chapter 3), one curve for pulling, braking and cornering together. `VEHICLES.md` has the interface for drawing.

| `vehicle_checks.cap`, a made-up truck of 1,760 kg | Got | By hand | Out by |
|---|---|---|---|
| load on the front axle | 9.7535 kN | 9.7506 kN | 0.03% |
| tyre dragged at a slip of 3 in 100 | 2.16014 kN | 2.16016 kN | 0.001% |
| coasting from 20 m/s slows by | 0.114374 m/s2 | 0.114385 m/s2 | 0.01% |
| pulled by 4,000 N gains | 2.0941 m/s2 | 2.0947 m/s2 | 0.03% |
| and throws on to the back axle | 1.1619 kN | 1.1625 kN | 0.05% |
| wheels locked from 20 m/s stops in | 25.38 m | 25.35 m | 0.13% |
| top speed on 40 kW | 37.43 m/s | 37.48 m/s | 0.14% |
| steered 0.2 at a crawl, turns about a point | 13.823 m away | 13.813 m | 0.07% |
| steering needed for the turn it made at 20 m/s | 0.01987 | 0.02 given | 0.65% |
| locked on a hill of 45 degrees slides at | 1.3893 m/s2 | 1.3869 m/s2 | 0.17% |
| tracked vehicle, 10,140 kg, pulled by 20 kN gains | 1.55505 m/s2 | 1.55547 m/s2 | 0.03% |

Also: braked on a hill of one in five for 20 s it creeps 13 micrometres; one track against the other turns it on the spot, slower than it would without slipping; a tracked vehicle climbs a step 450 mm high by its nose; the same drive over rough country repeats to the last bit; and stepping allocates nothing.

![A tyre pressed on rough ground, and a tracked vehicle over it](images/vehicles.jpg)

**What the first runs found.** In the engine: dampers acted before the next joint had handed on its load, so the truck stood 12 mm low; pull was reckoned at the tyre's unloaded radius, 2.8% too much; and with tracks running opposite ways their mean speed was nought, so power had no limit. In the checks: two sums were too simple, one leaving out the tyre's own curve and one the weight that the leaning hull carries back; and on rough ground the truck had been given too little throttle to climb out of a hollow. The sums were corrected by hand calculation, given in the program, and no tolerance was changed.

David then saw that the tracks were wrong: they sank into the ground, flared at the front and gaped where they bent. The track now has a raised wheel at each end, in the physics as well as the picture, and is drawn as links hinged end to end round the tightest loop the wheels allow, resting on the ground.

He then asked that the tyre change shape and that nothing be drawn under the ground. A tyre is now drawn flattened on to the ground where the physics presses it, its walls bulging by six tenths of the squeeze (assumed), at its true size: 17 mm under 6.5 kN. A track now feels the ground across its whole width and not only along its middle, each end of each hinge is lifted to the ground by itself, and a steel track gives a third as much as it did. `drawn_checks.cap` drives both vehicles over rough country and looks at 18 million places on the picture's triangles: the deepest under the ground is 1.8 mm for the truck and nought for the tracks (2 mm allowed, set before the first run). It also found that the tracks had been drawn four times too wide.

**Still crude**

- **Every tyre, spring and ground figure is assumed.** Nothing has been compared with a real vehicle.
- Ground is hard: nothing sinks, so sand and mud are only low friction.
- The tyre's self-centring and its wear are left out, and grip does not fall away once it slides, as real rubber's does.
- Wheels touch only the ground: they pass through loose bodies. The hull does touch them.
- The engine is a power and a greatest pull, with no gears; every driven wheel gets the same, as through open differentials.
- A track is felt only where a wheel presses it: between wheels it bears nothing, so it does not bridge a narrow ditch as a real one does. It cannot be thrown, and its tension and the weight of its links are left out.
- Run at 480 steps a second or more. The truck takes 0.9 ms a step on one core, so less than half of real time; a dozen at once would not keep up.
- The two vehicles are invented, and drawn plainly.

### The Abrams on this engine

`lib/tank.cap` stands the M1A2 Abrams of the digital twin programme (#1228) on these springs and tracks. Its outward shape, its wheels and, for the photographs, its ground are the twin's, read and not changed. The twin's Abrams ran at one steady speed on springs that did not move; this one drives, brakes and turns on her tracks.

![The Abrams on rough ground](images/abrams.jpg)

| `abrams_checks.cap` | Got | Should be |
|---|---|---|
| her road wheels bear, standing | 657.04 kN | 657.05 kN, 67 tonnes |
| she stands, against the height she is drawn at | within 1 mm | 0 |
| what holds her up over rough country, six seconds, less her own rise and fall | 657,050 N | 657,069 N |
| flat out on the level after a minute | 66.6 km/h | 67 km/h, published, to which the driver holds her |
| deepest anything is drawn under rough ground, in 8.7 million places | 0.0 mm | 0 (2 mm allowed) |

Published: size, weight, power and top speed (`research/keel-twin/SOURCES.md`). **Assumed: everything else**, including where her weight lies, her springs and dampers, what her wheels and tracks weigh, how much of the power reaches the tracks, and her grip; `lib/tank.cap` lists them. She is held to her published speed, not found to reach it. As `research/keel-twin/SCOPE.md` has it, this is how she moves and nothing more: no armour, weapon, sensor or performance in a fight.

**What the film showed that the checks had not:** her tracks bore 59 tonnes on the average and she would not pass 16 km/h. The square block that stood for her hull had a nose she has not got, and it dragged. She now has a bow that slopes and a stern that overhangs, and the check above adds up every push on her. She still touches the sharper crests with her belly, which bears 4 of the 67 tonnes and holds her to about 20 km/h of the 25 asked: on ground this rough, with the supposed springs, that is what the sums give. A check that she should keep 21 was a guess of mine and was taken out.

**Still crude:** her turret does not turn, her skirts do not swing, and the track throws up no dust. In the film the ground is a plain surface; the photographs use the twin's own, on which she really stands, but she is still in them.

### Stage 5: water and air

![The Enterprize in a short sea](images/sea.jpg)

*#1219's Enterprize with her rig, on a sea 1.3 m high. The water that is drawn is the water that lifts her.*

    Swell sea=swell(1025);  sea.wave(si(30,1),si(5,10),0,0);          // 30 m long, 0.5 m from the middle to the crest
    Wetside s=box_skin(si(1,1),si(1,2),si(1,1));                      // or sea_skin(hull,...), from #1219's hull lines
    sea.at_step(w.ticks,w.hz);  s.afloat(b,sea,air(),w.hz);  w.step();
    Air a=air();  a.blows(si(5,1),0,0);  a.on_ball(b,radius,G_F,w.hz);

There is no rule for boats. Each step, every triangle of a closed skin is cut at the moving surface and the pressure on its wet part is added up exactly. Floating, trim, righting and rolling come from that sum. Waves are a sum of Airy's trains for deep water.

| `water_checks.cap` and `sea_checks.cap` | Got | Known | Out by |
|---|---|---|---|
| a box 0.7 as heavy as water, middle below the surface | 0.200000 m | 0.2 m, Archimedes | under 1 millionth |
| a square log half as heavy as water floats on its edge | 45 degrees | 45 degrees | 5 millionths |
| righting arm of a 4 m broad box, heeled 20 degrees | 0.315223 m | 0.315223 m, wall-sided formula | under 1 millionth |
| bobbing period, added mass 0.6 | 1.794571 s | 1.794587 s | 9 millionths |
| rolling period, added inertia 0.3 | 3.23499 s | 3.23524 s | 76 millionths |
| lift of a small wave on a flat bottom, over its height | 23.532 m2 | 23.545 m2 | 0.055% |
| a raft on a swell 200 m long and 2 m high | follows within 2 mm | the surface | |
| water put aside by the Enterprize's lines | 68.87 m3 | 68.98 m3, by level slices | 0.17% |
| table tennis ball, steady fall | 8.77476 m/s | 8.77471 m/s, drag equal to weight | 5 millionths |
| 100 g ball after three seconds, Cd 0.5 | 18.03695 m/s | 18.03694 m/s, V tanh(g t/V) | 1 millionth |
| creeping ball, Cd times Re | 24.05 | 24, Stokes | 0.19% |
| ball and feather without air | fall together | the same, to the last bit | nought |

These compare the sums with formulas. **Nothing here has been compared with a tank test, a real ship's motion or a wind tunnel.** The table tennis ball checks that drag and weight balance, not that 0.44 is right for one.

**Three things the checks found.**

- `ship.cap` of #1219 makes the Enterprize's lines put aside 78.6 tonnes. Two other ways of adding up the same lines give 70.6 and 70.7. It appears to look up her breadth by the rail's length at every depth, though her stem rakes. Her published weight is 72 tonnes, so these lines float her 29 mm deeper than they are drawn. `ship.cap` belongs to another session and is not changed.
- She first rolled to 33 degrees. The sails were a steady push, which leaves out that sails steady a ship. They now meet more wind as she rolls to windward, by a slope worked out from her published sail area, 190 m2, and an assumed wind (`lib/passage.cap`). She now heels to 16 degrees at most in three minutes. It was missing physics, not a number changed until the check passed, but two of its three figures are assumed.
- The sea came out 8% too low, because two of its wave trains fell on the same place and cancelled. No two may now share one.

**Known:** her weight. **Assumed:** her centre of gravity (0.9 m below the metacentre) and how her weight is spread; added mass and inertia; damping by the waves she makes; drag on her hull; the push of her sails and the helm that holds her course; the feather.

**Still crude:**

- She does not disturb the sea: no bow wave or wake that acts on anything, no spray, no water on deck. Rain and leaks do not fill her, even through a broken plank.
- Added mass and wave damping are numbers given by hand, not worked out from her shape, and they do not change with the length of the waves.
- The water's movement is taken at her centre, not along her length. Deep water only: waves do not shoal or break.
- Her colour is one red-brown to the water, after David, who crews in her, and a photograph. The colour of her bottom paint is not known here.
- The sails, rig and yards are stiff, and the crew is missing. The repeating sea is 113 m across. Ripples under 8 m long are seen but not felt.
- Pushes on her, such as sails, lines and the rock, move her added mass too; blows from other bodies of the world do not.
- Balls do not swerve with spin, and the sudden fall in drag at high speed is left out. Feathers and leaves only: no wings.
- In real time she takes about half of one core at 120 steps a second.

### Lying to her lines

![At a timber wharf in a swell](images/moored.jpg)

`lib/tether.cap` is a line between a place on a body and a place ashore: it hangs in a true catenary, stretches, pulls and parts. `Buffer` is a fender against a wall. `lib/alongside.cap` puts the Enterprize at a berth with #1219's four lines and five fenders.

| `tether_checks.cap` | Got | Known |
|---|---|---|
| level chain, a = 5 m: its pull, and its sag | 49.99999 N, 2.715403 m | 50 N, 2.715403 m |
| hung from its lowest point | 49.99997 N | 50 N |
| light line, 20 m, stretched 100 mm | 8.000004 kN | 8 kN, EA times the stretch |
| a tonne between two taut lines, period | 1.936604 s | 1.936608 s |
| a wind of 12 kN off the quay, held by lines and fenders | 12.009 kN | 12 kN |
| the ship surging on her lines, period | 1.8536 s | 1.8554 s, mass and added mass on the lines' stiffness |

Two of these failed at first because the checks were too simple. She was still swinging on her lines when the wind was read, so it is now a mean over two minutes. And surging also pitches her, which the formula leaves out, so she is held from pitching for that one check; free to pitch, she surges in 1.66 s. No tolerance was changed. The memory check found a fault of mine: a line let go fast could reach a pull of nought, and the next sum divided by it.

In a swell of 0.6 m and 5.5 s with 5 kN of wind off the quay, no line passes 47 kN in two minutes; in 1.3 m, 84 kN. **Assumed:** the lines' stretch and strength (200 kN), how taut they are made, and the fenders.

**Still crude:** the line is always at rest in its curve and does not swing, snatch or touch the ground or water. The quay sends no waves back and gives no shelter. Nobody tends the lines as she moves, and there is no tide.

### Damage to a planked ship

`lib/timber.cap` holds how a plank bends, scores, dents and breaks. `lib/siding.cap` puts it on one side of #1219's Enterprize and works out the loads as she touches a pile or a rock. `lib/scarred.cap` draws the marks, and only that file knows about drawing.

    Siding s=siding(hull_enterprize(),1);Post p=pile(x,z,radius,seed);      // or boulder(x,y,z,radius,seed)
    s.bear(ship,p,hz);water_on(ship);w.step();                              // each step
    s.survey();                                                             // what a surveyor would write, plank by plank

| `timber_checks.cap` | Got | Known | Out by |
|---|---|---|---|
| moment under a load on a plank over many frames, of F L | 0.170753 | 0.170753, three-moment equation | 1 millionth |
| load that breaks a 150 by 45 mm Huon pine plank | 51.692 kN | 51.692 kN, by hand | 1 millionth |
| its stiffness between frames | 19.706 MN/m | 19.704 MN/m, by hand | 123 millionths |
| groove from 100 N on a point, wet jarrah | 0.52841 mm | 0.52842 mm, by hand | 9 millionths |
| greatest load, 72 t on to a pile at 0.2 m/s | 20.281 kN | 20.310 kN, v root (k m) | 0.15% |
| energy the ship loses on a rock at 1 m/s | 7.749 kJ | 7.761 kJ, work done on her side | 0.16% |
| the same with half the step | 7.744 kJ | 7.749 kJ | 0.07% |
| give and bending of a plank whose nails stretch or are gone, or that ends near by (`sprung_checks.cap`) | 18 cases | finite elements | under a thousandth |
| what one 11 gauge copper nail bears | 1.6919 kN | 1.6919 kN, by hand | 6 millionths |

Also: a tenth the speed gives a tenth the load, a pile she misses leaves no mark, the same accident repeats to the last bit, and stepping her along a pile allocates nothing. These show that the sums are right, not that the ship is: **no damage here has been compared with a real accident.**

On the first run four checks failed. Three were real: numbers as small as a plank's second moment of area were losing three digits, and are now carried more finely. The fourth was a mistake in the check, which stopped before the slow ship had reached the pile. No tolerance was changed.

**The two accidents.** Coming in to a pier pile at 0.6 m/s ahead and 0.15 m/s sideways, she rubs on her wale, the timber that stands out from the side to take it: 2.4 tonnes, marks over 1.8 m, and a few scores, the deepest 3.3 mm, from a bolt head. The rubbing strake is nicked, the planking is untouched and nothing breaks. My first version cut the pile off below the rubbing strake because these timbers were not modelled, and so put the scratch on the planking; David saw that it was in the wrong place. He also saw that a round timber pile does not cut clean gouges: hard points had been let sink as far as their load would take them, and now stop at the height they stand out. A steel fitting that stands 10 mm proud still gouges, because `stands` says so. Along a rock at 1 m/s she takes a blow of 46 tonnes, and three strakes under the bilge break between frames in seven places, two of them at a knot. Nails are drawn at thirteen frames, the worst by 32 mm. (Before 25 December the water in both was a stand-in, and the figures were 2.0 tonnes, two strakes, five places and nine frames.)

![Lower in the water, five minutes after](images/holed.jpg)

**Holed, and filling (`lib/holed.cap`).** At 1 m/s the rock opens no seam. At 2.5 m/s, 5 knots, it breaks 18 bays and parts 34 fastenings, and 96 litres a second come in. The deeper she sinks the faster it comes. With nobody pumping, her deck is level with the water in about eleven minutes in a flat calm, and in a little over nine on the ripples 80 mm high of the film: small changes move where the rock catches her, and so how much opens. Four minutes after she is clear, her lines at the depth she has reached hold up 99.2 tonnes; she and the water aboard weigh 99.1. **That shows the sums agree, not how long a real ship would last:** her plank thickness, her fastenings and the size of the gaps are assumed.

**Dents, changed on 25 December.** `timber.cap`'s `dent_depth` made dents too deep, so a rock now dents her by `dent_timber` of [`research/keel-materials`](../keel-materials/README.md), which agrees with published hardness tests in five timbers. On the rock at 1 m/s, with no water, as the checks have it, the deepest dent goes from 19.0 mm to 6.0. Her motion is the same to the last bit, and so are the loads, the scores and the breaks. No test of anything as broad as this rock was found to compare it with.

**Her own planks, from 25 December.** Until now every plank was the average of its timber, clear and straight. Now each has its own strength, stiffness and hardness, spread as clear green timber is (Wood Handbook, table 5-6: 16, 22 and 20%), and its own slope of grain, and one bay in eight has a knot. What knots, slope and size cost comes from `real_timber` in `research/keel-materials`. It is done by dice, so the same ship always has the same planks; `s.pick(7)` builds her again from other trees, and `s.alike()` puts the averages back. With them alike she does to the last bit what she did before, which `timber_checks.cap` holds her to.

**Her fastenings and seams, later on 25 December.** Until now her planks had no ends, were glued to the frames and did not touch each other.

- **Ends.** A plank stops at the frame nearest to where #1219 draws its butt. Beside a butt it bends more for the same load, and a quarter of her bays are weaker for one.
- **Nails.** Pressed in at one bay, a plank lifts off the frames beyond and only its nails hold it. They stretch, pulling as hard as they did, and part after 31.5 mm. A broken plank that is driven in levers out the nails of the frames on either side. `lib/sprung.cap` has the rule, checked against finite elements.
- **Seams.** A strake pushed in drags on the strakes beside it, until it stands half its thickness past them. Then the caulking is gone and `s.lets_in()` says how much water comes through, in litres a second.
- `s.fastened(newtons,metres)` gives her other fastenings. `s.alike()` still puts back endless planks held fast, and she then does what she did at the start, to the last bit.

`programs/many_ships.cap` runs the same rock against her built from 24 lots of trees, with no water:

| Speed on to the rock | Average endless planks, held fast: bays broken | Ships of 24 that break one | Bays broken | Greatest blow, kN | Frames where nails are drawn 1 mm, and parted, in all 24 |
|---|---|---|---|---|---|
| 0.15 m/s | 0 | 0 | 0 | 53 to 82 | 0 |
| 0.20 m/s | 0 | 0 | 0 | 67 to 107 | 0 |
| 0.25 m/s | 0 | 4 | 0 or 1 | 75 to 133 | 28 |
| 0.30 m/s | 1 | 6 | 0 or 1 | 76 to 158 | 42 |
| 0.50 m/s | 1 | 24 | 1 or 2 | 91 to 256 | 48 |
| 1.00 m/s | 4 | 24 | 4 | 307 to 652 | 180, parted at 32 |

- **A quick blow is not a slow test.** Timber broken in one second bears a tenth more than in the usual test of five minutes (Wood Handbook), and her blows are over in a fraction of one. Until this was counted, 1, 5 and 18 ships broke a plank at 0.20, 0.25 and 0.30 m/s; now 0, 4 and 6 do. The first column leaves it out, as it leaves out everything since her planks were all alike.
- **Nails hardly change when a plank breaks.** With fastenings that never stretch the same number of ships break one at every speed. What nails change is how much of the plank is loose afterwards.
- **The seams' drag is a guess, and matters less than it did.** With none, 0, 5 and 6 ships break a plank at 0.20, 0.25 and 0.30 m/s; with twice as much, 0, 2 and 6.
- **Blows add up, a little.** `programs/many_blows.cap` strikes each of the 24 ships eight times at the same place. At 0.25 m/s 4 have broken a plank after the first blow and 5 by the eighth; at 0.30, 6 and then 8. Without tiring there would be no more after the first. Drawn nails do not go back in, and loose ones spread from none to 16 frames at 0.30 m/s, but they break no more planks.
- **No water comes in** in any of these runs: her planks are stove in less than half their thickness.

**Faster.** The side worked out her shape again at every step. Now that is done once, and a step costs 45 microseconds along a pile and 28 on the rock, where it was 377 and 336.

![Grooves along the wale](images/scraped.jpg)

![Broken planks](images/broken.jpg)

**Known:** 72 tonnes, frames 14 inches apart, jarrah below and Huon pine above ([onlymelbourne.com.au](https://www.onlymelbourne.com.au/enterprize)); jarrah's strength when wet, 68 MPa, 10,000 MPa and 5.7 kN Janka (Western Australian Department of Conservation and Land Management).

**Known from a rule and not from her:** two 11 gauge copper nails for each plank at each bent frame, clenched over roves, is what the UK asks of planks 45 mm thick ([MGN 628, part 7](https://assets.publishing.service.gov.uk/media/65ae5ced75154600107b4ac8/MGN628_Part_7_Wood_Construction_R07.20.pdf)). All that was found about hers is "bronze and copper fastened", [on a page that sells cruises](https://www.adrenaline.com.au/en/melbourne/melbourne-sailing-1hr-tall-ship-cruise-aboard-enterprize-williamstown-). The copper's strength, 248 MPa, is the materials library's.

**Assumed:** planks 45 mm thick; three nails in strakes over 150 mm wide; the size of a nail's head and how far a nail stretches before it parts; how hard her seams press and drag, and that they let go at half a plank's thickness; how many knots she has, how wide, and how far her grain slopes, for nothing was found on her own timber; that a plank strong for its kind is as stiff for its kind; the wale, rubbing strake and rail cap being Huon pine, of the sizes #1219 draws; every strength figure for Huon pine (62 MPa in bending; `research/keel-materials` now has 76 dry from a published table, and works out 69 for planks in damp air and 60 at 18% moisture); strength across the grain; friction of 0.3; that 0.6 of the load rests on hard points, how many and how sharp they are and how far they stand out; the wear of smooth wood on painted wood (K = 0.005), and paint 0.2 mm thick; a broken plank keeping a tenth of its stiffness; the pile's size, length and stiffness; and how the ship resists turning.

**Still crude**

- The keel and frames take no damage, and she cannot yet settle on her keel on a shoal.
- Water comes in only through opened seams, not through the break itself or round drawn nails. It lies still in the middle of her; in a real ship it runs to the low side and makes her tender. Nobody pumps. Once her deck is under, the sums mean nothing.
- The wale bends as if by itself between frames, with no help from the planking behind it. It has no fenders hung over it, as a ship alongside would.
- Each bay of a plank breaks by itself: a crack does not run along the grain. A butt cannot spring outwards by itself, and nails drawn only a little hold the next time as if they were new, which leaves a plank up to an eighth too stiff. Tiring goes by tests of small clear pieces under many quick bendings; nobody seems to have tested a few heavy ones.
- Butts are taken to lie on frames, though #1219 draws them anywhere. The pictures show neither drawn nails nor open seams.
- Where the crack runs and how the splinters lie is drawn by dice. Only the place, the load and the depth come from the physics.
- Where a rock bounces along her side is sensitive: small changes move the breaks from bay to bay, though the energy hardly changes.
- These two pictures are from the quick renderer and are not mistakable for photographs: marks step in 4 mm cells, bare timber shows no grain, and jarrah comes out too orange in the low light.
- The pile is drawn upright although it is worked out as bending.

### Where it is bad

- **A double pendulum let go high** turns at about 20 radians a second, and at 240 steps a second its energy strays by **2,798 ppm**. The first tolerance written for it was 1,000 ppm at 240 steps; it failed. It is under 1,000 at 480 (759). The check now asks for that, for no drift in ten minutes, and for the error to fall as the square of the step. Its error at 240 is reported, not hidden.
- **A big heap falling is slow.** One core of a 2.3 GHz Xeon, a step:

| Bodies | Free flight | On a slope | Boxes heaping up | The same heap asleep |
|---|---|---|---|---|
| 100 | 0.09 ms | 1.0 ms (was 1.5) | 6.5 ms | 0.08 ms |
| 1,000 | 0.87 ms | 7.5 ms (was 16.7) | **79 ms** | 2.6 ms |
| 5,000 | 6.0 ms | 26.9 ms (was 86.8) | **455 ms** | not timed |

  At 240 steps a second a step has 4.2 ms. So only some 70 boxes can crash together in real time, though thousands may lie still.
- **A cradle loses 0.2% of its energy at each passage.** Each bounce is worked out as if the balls were free, and the pins then take back what does not suit them.
- **In a tight heap a body can sink 1 to 2 mm into another**, and wedged ones shuffle by hundredths of a millimetre until they sleep.
- **A scene that cannot be**, such as a rod pinned inside the ground, winds itself up until the program stops.

Mistakes the checks found, stage 1. The value of g typed into the tests was wrong by 5 ppm, which showed as an error in free fall that the method cannot have. And masses were first counted in units of the heaviest body, which overflowed with a marble beside a roller; each blow is now counted in units of the lighter body.

Stage 2. Towers fell for four reasons, one behind another: blows were handed from step to step by the names of corners, which change when two outlines coincide; a corner outside an outline by a hundred-millionth of a metre was cut off, and its support with it; the choice of four places out of eight wavered; and easing out overlaps in haste shook the stack.

### People on their feet

`lib/footing.cap` holds one rule for anybody who stands or walks: **the ground pushes only from under a sole that is down, no harder than their weight and its grip allow**. `upright(...)` gives a sealed `Upright`: a program can put a foot down, lift one, choose where under the soles to push from, and shove, and cannot write where somebody is or how fast they go. Their weight is carried on legs of one length (a linear inverted pendulum), so from any push it can be worked out where they will be a step later (Hof, Gazendam and Sinke 2005, "the condition for dynamic stability"). A foot that is out of reach, or the last foot on the ground, is refused. `footing_checks` has 20 checks, all passing. `keel-athletes/lib/afoot.cap` walks people on it. It does not know heights: no stairs, slopes or jumps, and it hands over to the rest of the engine when somebody falls.

## Nothing goes through anything

At the end of every step no two things stand further into each other than a thing under load sinks in: 2 mm, or a tenth of a thin thing's half thickness. It is part of `w.step()`, for every body and all the ground. There is nothing to call and no way to turn it off, so what is drawn after a step is clear.

What is moved by hand (a held body: a door, a person's limb) keeps the rule too. Ask for the place, step, then draw it where it got to:

```
w.carry(i,x,y,z);  w.step();          // move a held body there; it pushes loose things and stops at what will not move
w.carry_pill(i,x,y,z,x2,y2,z2);       // a held pill, by the middles of its two round ends
w.held_back(i);                       // then bodies[i].h1 h2 h3: how far it is from where it was asked to go, metres
w.bodies[i].crew=7;                   // parts of one thing, such as one person, have one number and may overlap each other
w.appear(i);                          // after put(): it was not there before, so it did not sweep through what lies between
w.settle_now();                       // when something was put somewhere and is drawn before the next step
```

The usual blows stop nearly everything. Whatever is still too far in is moved apart. Where there is no room, what is in the way goes back to its place at the end of the step before, which was clear. What moves further than its own thickness in a step is followed along its way, so it cannot jump over a thin wall. A real touch is still a touch: fingers close on a rope and stay on its surface.

`clear_checks` measures every pair of things after every step, not only those the engine thought were near: a door driven through a ball, a hand sent through a wall, a ball squeezed between a hand and a wall, two people walked into each other, balls at 200 m/s against a loose 4 mm sheet, loose things that meet too fast for one step to see (what they carry between them is what they brought, within a thousandth), and fifty things stirred by hand in a box for five seconds. With the rule taken out of `step()`, six of the ten checks fail.

What it does not cover:

- Two bodies that share a pin, and parts of one crew.
- Held bodies that have never moved, among themselves and against the ground: a wall may be built of blocks that overlap.
- What is drawn must fit inside its body. The engine knows the body, not the picture: a sleeve drawn outside the pill of an arm can still go through a wall.
- Rope and water, which have their own programs, unless they are made of bodies here. Cloth has its own rule, below.
- Things that begin inside each other with no room to part. `w.tangled` counts them, and it should be 0.
- Moving something out of the way takes no account of its weight, so what is squeezed by hand can jump by a few millimetres.

### Games that do not use the engine

`lib/apart.cap` gives any game the same rule with nothing else to load: people, bats, balls and posts, all as rods with round ends, in the units of `keel-athletes`.

```
Apart f=keep_apart();   int post=f.fixed("the post");   int her=f.owner("goal attack",70000);   int r=f.rod(her,rad,give);     // once; grams, and 1/32 mm
f.at(r,x,y,z,x2,y2,z2);   f.look();   f.push(r,end,axis);          // every frame: where the game would have it, and how far each end is asked to yield, for a body to bend by
Clear c=f.settle();   c.x(her);   c.stays(her);                     // where she can be: moved this far, or, seldom, drawn as she was drawn last
f.says(20);                                                         // what had to be put right, the worst first, so that whoever wrote the movement can mend it
```

`Clear` is sealed: only `settle()` can make one, so a game that draws what a `Clear` says cannot draw one thing going through another. Each thing is followed along its way from the frame before, however fast it goes. The lighter gives way more. What cannot be parted is put back where it was drawn last, which was clear.

`apart_checks`: a ball at 160 km/h a thousand ways past a stump, 566 of them through it, and none went through; a bat through a hanging ball 200 times; two people who run into each other; eighteen people pressing into one place too small for them. Distances are measured there another way. Thirty-six people take about 1 ms a frame on one core of this cloud machine; a crush like the eighteen takes far longer.

A bat is an owner too: `f.carries(her,bat)` takes it where she goes, and it is kept out of all of her but the hands and forearms that `f.holds()` names.

It does not cover one body's own limbs, which `keel-athletes` keeps right; and things that begin inside each other with no room to part are only counted, in `f.tangled`.

### Sails and clothes

`lib/spread.cap` keeps any cloth clear of ropes, spars, limbs and other cloth just before it is drawn, whether a solver moved it or it is only a drawn shape. It needs no other file.

```
Spread s=open_spread(25,17,false);  s.put(i,x,y,z);  s.hold(i);     // points in rows, 1/64 mm; hold what is laced or stitched
Bars b=bars_();  int k=b.thing(-1);  b.bar(k,x,y,z,x2,y2,z2,r);   // a shroud, behind the sail; a limb is two or three bars
int bad=s.clear_of(b);                                   // 0: nothing goes through; the points in s.x are where to draw it
```

- **The cloth yields, not the rope.** It is dented over what is in its way and the dent is spread, so that it looks laid against it. It lies at least half a millimetre off.
- **It remembers sides.** A rope that jumps right across a sail between two frames takes the sail with it.
- **Say which side a thing is on where you know**, as for shrouds: 1 or -1, by the way (next row) x (next column) points. With 0 the longer part of it decides, and that can be wrong for a sail braced hard round.
- `clear_of` gives how many places it could not put right. What is held does not yield, so a corner made fast on the wrong side of a shroud cannot be put right: move the corner.
- **For cloth in folds round a body**, a skirt or a coat, call `clear_of_limbs(b)` instead of `clear_of(b)`. It works out which part of a limb is outside from where it goes through, and carries the folds over it together. It does not notice a thing that jumps right through between two frames; a cloth solver does that. `clear_of` is for sails, sheets and thin tubes: it spoils cloth in folds.
- `cuts_through(s,b)` counts places cut, worked out another way, for any program's checks.

`spread_checks`: a sail braced round fifteen ways among eight shrouds and a stay was cut in six of them and is in none; a rope jumping 1.5 m through a sail; an arm out through its sleeve; a vest through a shirt in 153 places; two sails through each other in 171; and a hand and a knee through a folded skirt. A sail of 425 points among nine ropes takes about 5 ms on one core of this cloud machine. Afterwards a second frame makes nothing new in memory.

On clothes from `keel-cloth`, on a figure walking in a gale (seven outfits, 40 frames each, measured once and not part of the checks), the middles of forearms and legs went through the cloth in 389 places before and 10 after. The ten are beside a waistband, which is held. Where a hand swings through a skirt the cloth is moved by up to 0.2 m, so a solver that pushes the skirt with the arm would look better.

It is not a cloth solver: a dent takes no account of stretch, and the cloth's speed is not changed.

## How it works

- **The step** is RATTLE (Andersen 1983): half the push, move, half the push, with the pins and the ground satisfied at both ends. It is exact for a constant force and treats past and future alike, which is why energy does not drift.
- **Turning** keeps angular momentum, which nothing changes in free flight, and works out the rate of turn from it (Touma and Wisdom 1994; Dullweber, Leimkuhler and McLachlan 1997). Balls and anything with an axis of symmetry turn exactly, but for rounding.
- **Touching.** Flat solids are compared by separating axes, and the nearest faces clipped to each other; round ones by nearest points. The four places of one face are solved together, then faces in turn, there and back, up to ten times or until nothing changes. Small scenes get more turns.
- **Bounces** are taken one at a time in the order they happen within the step, each at its own moment. That is why a cradle works, and why a perfect ball keeps its energy.
- **Friction** is Coulomb's: one coefficient, the same moving and still.
- **Range.** `lib/number.cap` states it: speeds to 512 m/s, spin to 1,000 radians a second (anything faster is slowed to that, and nothing turns more than 3.8 radians in one step), bodies from 5 mm in radius, within 512 m of a slope's own point. The checks try the edges.

## Still crude

- **Hills are felt by corners.** A ridge can come up through the middle of a flat face.
- A drum is truly round on a slope but has sixteen sides against anything else.
- Two bodies that share a pin do not touch, nor does the ground touch what is pinned to it.
- Friction at a bounce is worked out for one instant; real rubber grips and springs back.
- Pins have no friction, limits or motors: use a ball joint or a hinge for those.
- A drum standing on its end rests on eight points, not a circle.
- Friction belongs to a body or a slope, not to a pair of materials.
- Every size, mass and friction here is **assumed**, chosen for the test; none was measured.
- The film uses the quick renderer: shadows are stepped and the walls show faint smudges. The still is cleaner but is not mistakable for a photograph: no texture in the timber, no wear.
- In the film the double pendulum's "theory" is its energy at the start, since its path has no formula, and it is worked at 960 steps a second.
- Native x86-64 only. Nothing is proved in HOL, none of this is in CI, and the repository's full suite was not run.

## Pictures

`research/keel-physics/pictures.sh` draws about 3,120 numbered PNG frames and seven stills, in about five hours on two cores. ffmpeg, outside the product, can join them. [Keel's Acceptable Use Policy](../keel-k7/ACCEPTABLE-USE.md) applies. No weapons, ballistics against targets, blast or injury belong here. On 24 December David made one exception, for later: a historical scene of the Light Horse at Beersheba in 1917. It will be a stage of its own, from published histories, and may become a game. That stage has begun, apart from this engine, in [`research/keel-1917`](../keel-1917/README.md). For that game he also allowed the flight of bullets and shells of 1917 to be worked out, in a library apart from this engine; what a hit does is decided by game rules. There is no model of wounding, of what a blast does to a body, or of aiming tables, no gore, and nothing of weapons now in service.
