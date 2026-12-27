# Keel digital twins, beginning with the Royal Australian Navy

**Status:** experimental prototype, stacked on #1219. First increments towards gates KS1 and KS2 of [Keel Science](../../docs/KEEL-SCIENCE.md). Not a supported contract.

**Unofficial.** Made from published figures. No part of it is the Navy's, Defence's or a shipbuilder's, and none of them has seen it. Not for navigation, design, stability, maintenance or operations. Read [SCOPE.md](SCOPE.md) before adding anything.

![The fleet to one scale](images/fleet.jpg)

Two things are being built here: **libraries** that make each new twin quicker to make than the last, and **ships** that prove them. All of it is Capstan, compiled by the native compiler. It uses the Capstan mesh, material and noise libraries of #1219 and Shroud's pixels, text and PNG writer. It uses no C host, shader, graphics driver, JavaScript or Python. `check.sh` is a shell script that starts the compiler, because `run()` cannot yet start a program.

## Libraries

To add a twin of your own, start with [MAKING-A-TWIN.md](MAKING-A-TWIN.md): the steps, what to reuse, and what earlier ones taught.

| Library | What it does |
|---|---|
| `science/real` | Real numbers without floating point: the same answer on every machine |
| `science/quantity` | Length, mass, speed, force, power and so on as sealed types. Adding tonnes to metres does not compile |
| `science/evidence` | `Published`, `Assumed`, `Observed`, `Estimated` and `Simulated` are unrelated types. A simulation cannot be passed off as a measurement |
| `ship/form` | A fair hull fitted until it displaces the published weight; its volume, wetted surface, centres and waterplane |
| `ship/resistance` | Holtrop and Mennen's resistance method, with the limits it is good for |
| `twin/asset` | A class as a model. Checks published figures against each other and says which it set aside, and why |
| `twin/telemetry` | Judges each report once: duplicate, late, impossible, stuck |
| `twin/condition` | Estimates growth on the hull, with its uncertainty, and notices when something real has changed |
| `twin/synthetic`, `twin/trial` | A ship that never sailed, whose true state is sealed. It is given only in exchange for an estimate, to mark it |
| `yard/yard` | A ship described as a short list of parts: houses, bridges, masts, funnels, decks, cranes, numbers. The library lays the plating, both sides, windows, doors, rails and boot top |
| `water/sea` | Open water for any vessel, by wind speed. #1219's sea carried from its C host and shaders into Capstan |
| `yard/upperworks` | Masts, funnels, bridges and hangars as eight-cornered blocks whose sides may slope, and what is fixed to any side of one: windows, louvres, flat panels, platforms. Also pole and lattice masts, hose posts, flight-deck nets, openings in the ship's side with boats in them, stern doors |
| `yard/trappings` | The small things: doors, ladders, pipes, cable trays, fuse boxes, lamps and life rings on any wall; boat cranes, winches, anchor cables, raft racks, wires and halyards; and what is painted on the side, from draught marks to the T where a tug may push |
| `yard/fittings` | Doors, ladders, louvres, lockers, hose stations, cable trays, liferafts, aerials, bitts, scuppers and the ensign, put on every ship without asking |
| `yard/crew` | Somebody posed by #1219's bones; spray thrown from the bow; pitch and heel |
| `yard/aboard` | A ship's company on deck: the shared people of Keel, whole, as `people/on_deck` writes them down |
| `render/tree`, `render/path` | **The reference renderer.** Follows light as it bounces: sun, sky, plate to plate, ship to sea and back |
| `yard/loft` | Smooth bodies through a few ribs, for anything faired: curves that never overshoot, blended skins, wings and fins from their taper, swellings |
| `render/coats` | Paint laid out on plan, side and underside drawings, that stays on the skin as she turns; clear shells that light goes through; hot metal |
| `air/airframe` | An aircraft from lofted shells, set at any attitude; and its surface, volume and girth measured from what was drawn |
| `land/airport` | Any airport from a list of what lies where, with stands that fill themselves and a check that every aircraft can taxi out |
| `air/hangar` | An aircraft described in a few lines: body, wings from their published area, fan engines, propellers, fins, winglets, cabin windows, windscreens, canopies with their crew |
| `air/rotor` | What a rotor does, by blade elements: thrust, power, coning, and the pitch and tilt it needs to carry a weight at a speed |
| `air/whirl` | Rotors and propellers shaped by that physics |
| `air/flight` | The standard atmosphere; drag, thrust, top speed and range in level flight |
| `land/ground` | Open country: rolling, rutted and stony, with grass, gums and far hills. One rule gives the height to the picture, the wheels and the grass |
| `land/ride` | How a vehicle settles on its springs on uneven ground, and how fast her engine can push her |
| `land/running` | Tyres with their lugs, wheels, and tracks laid link by link round their rollers |
| `land/plates` | Bodies of flat welded plate, with windows, doors, bolts, lamps, stowage and tools |
| `render/spin` | Things that turn while the shutter is open, each set to where it was at the instant of each sample. The blur and its shadow are recorded, not painted |
| `render/opening` | Doors, lids, canopies and ramps. Cuts a real panel out of any skin, flat or curved, and hangs it on a hinge or a rail. Its paint goes with it |
| `render/film` | A moving picture from a camera that stands still. The scene is traced once and well; after that, only where something moves or its shadow can fall |
| `render/patina` | Chips, scratches, scuffs, polish, soot and oil, at the places that earn them; and dust in the air |
| `land/dust` | Dust as something raises it: a rotor's wind, a ramp falling flat, a boot |
| `land/able` | Could a real body do it: how far hips and knees bend, and whether anything is under the weight |
| `land/boarding` | Somebody getting in. A palm is sent to the handle wherever the door has taken it, a foot to a step, and #1219's people do the rest |
| `land/touching` | Whether a body goes through anything solid |
| `land/dressed` | Puts whoever gets in into one of #1225's uniforms, and moves the cloth with them |
| `land/coachwork` | Pressed car bodies. One fair skin from a few curves, then cut exactly into panels, glass and lamps. Each corner carries the true direction of the skin, so gloss paint reflects without ripples |
| `land/motorcar` | Doors, windows, lamps, grilles, wheel arches and mirrors, each asked for in a line and made on both sides; side doors on hinges or sliding, tailgates, boot lids, bonnets, a ute's tail, and bus doors that glide |
| `land/kerbside`, `land/lids`, `land/climb`, `land/walk_on` | Somebody getting in and out by a car's door, opening and shutting a boot or bonnet, climbing to a truck's cab, and boarding a bus. `by_way` picks the right one for a door |
| `land/cabin`, `land/wheels` | Seats, dash, steering wheel, pedals and belts behind the glass; road wheels to the size printed on the tyre, in seven styles |
| `land/duty` | The laboratory drive that fuel labels come from, going up through the speeds, and turning round |
| `air/undercarriage` | An aircraft's wheels: a ribbed tyre squashed where it bears weight, a two-piece rim, a brake, and a leg that slides in itself |
| `air/standing` | An aircraft on the ground, opened up |
| `render/clean` | Takes the grain out of a picture traced with few samples, keeping edges, paint and waves |
| `render/flame` | A burning jet: seen through, shining on what is near, bending the air behind it. By eye |
| `render/decals` | Roundels, letters and stencils on a painted skin, sharper than the paint drawings and never back to front |
| `render/floods` | Floodlights: banks that light a field evenly, and how bright the sky is after sunset |
| `render/heaven` | #1219's atmosphere and lit clouds, carried from its shaders into Capstan |
| `water/sea` `long_swell()`, `yard/heavy` | Rough weather: a long swell of a given height, the way a ship lies on it (heave, pitch, roll), crests that break, spray off both bows, rain that hides the horizon and wets her. `SeaWeather` in `Eye.day` holds it; `fair_weather()` is none of it. The ride is a likeness for pictures, not a reckoning of any real ship's motion |
| `render/scene`, `render/light` | The quick renderer: two to three seconds a picture, for sheets and previews |

**A new ship** needs one entry in `navy/fleet.cap` (published figures, each with its source) and one in `navy/ships.cap`: about 1,500 to 3,500 characters a class. HMAS *Castlemaine* in #1219, modelled by hand and in more detail, took 16,763. The hull that is drawn is the hull that is calculated.

## What the models say

Speeds are foretold from published dimensions and power, with one efficiency (0.65) chosen for every ship before any comparison. None was fitted to the published speed.

| Class | Published, knots | Foretold | | Published by: speed; power |
|---|---|---|---|---|
| Hobart | 28+ | 28.7 | | [Navy](https://www.navy.gov.au/node/195), both |
| Anzac | 27 | 27.6 | | [Navy](https://navy.gov.au/node/182); [Seaforces](https://www.seaforces.org/marint/Australian-Navy/Frigate/Anzac-class.htm) |
| Canberra | 20+ | 21.7 | Beam over draught just outside the method | [Navy](https://navy.gov.au/node/179); [GlobalSecurity](https://www.globalsecurity.org/military/world/australia/hmas-canberra-3-specs.htm) |
| Evolved Cape | 26 | 24.2 | Outside the method: she is starting to plane | [Navy](https://navy.gov.au/node/168), both. Austal prints 25 knots for the boat it exports |
| Arafura | 20 | 22.3 | 11% high, not explained | [Navy](https://www.navy.gov.au/capabilities/ships-boats-and-submarines/hmas-arafura), both |
| Huon | 14 | 15.9 | 13% high, not explained | [Navy](https://navy.gov.au/node/192); [MaritimeQuest](https://maritimequest.com/warship_directory/australia/minesweepers/class_overviews/huon_class_minehunters_class_overview.htm) |
| Choules | 18 | 19.2 | A ceiling: only total generating power is published | [Navy](https://www.navy.gov.au/node/189), both |
| Supply, Leeuwin | 20, 14 | none | No driving power published by the Navy | Nothing is compared |

The models also found published figures that do not agree. Hobart's draught is printed as 7.2 m and as 5.17 m; a hull of her weight, length and breadth cannot float at either, so 7.2 m must reach below the hull and 5.17 m belong to a lighter condition. The Cape class's 3.1 m has the same trouble.

## Aircraft

![Every type](images/air-fleet.jpg)

**Fifteen types, 258 aircraft:** F-35A, F/A-18F, EA-18G, Hawk 127, PC-21, C-130J-30, C-27J, C-17A, KC-30A, E-7A, P-8A, 737 BBJ, MC-55A, Falcon 7X and MQ-4C. Each is a table of 700 to 1,600 characters in `airforce/types.cap`; the three built on the 737 share one of 2,100. The F-35A came first, was modelled by hand and takes about 14,000. Length, span and height are drawn to the published figures and checked. The shape between is by eye, and paint colours are supposed.

![C-17A Globemaster III](images/globemaster.jpg)

![E-7A Wedgetail](images/wedgetail.jpg)

### The F-35A

![F-35A turning over the sea](images/lightning-turning.jpg)

![Her cockpit and intake](images/lightning-cockpit.jpg)

![From behind](images/lightning-behind.jpg)

![Afterburner at last light](images/lightning-burner.jpg)

![Pulling up on a dull day](images/lightning-marked.jpg)

**Afterburner** (`render/flame`): checked by eye against US Air Force photographs of F-35As. By day the flame itself hardly shows: what one sees is patchy orange fire deep in a nearly black nozzle. At dusk it is a thin, threaded streak. It lights the tail and the pipe, the hot air behind bends the view a little, and the brightest parts spread as they do in a lens. Its colours, length and bead spacing are by eye; nothing about an engine is calculated. `Airframe.burners` says where an aircraft has one, so another type needs one line. `programs/burner_photo` takes stills; `programs/burner_film` lights it.

**Markings** (`render/decals`): roundels, serial and stencils, in one pale grey, reading the right way on both sides. They are set out as on A35-003 in a US Air Force photograph (Luke, 6 August 2018, public domain): a small roundel on the cheek under two pale strips, RESCUE in an outlined arrow, seat triangles, the last three low on the nose, the last two at the head of the fin and the serial small below the tail. That photograph does not show the wings' upper or lower faces, so the roundels there are supposed. The squadron's badge on the real one's fin is left off (SCOPE.md). The kangaroo is drawn freehand. A35-000 is a serial no real aircraft has. Sizes and places are by eye.

![Leaving Avalon, the You Yangs behind](images/lightning-avalon.jpg)

**Leaving Avalon** (`programs/avalon_film`): a film in five shots, on runway 36 with the burner catching, off the ground, wheels coming up, over the field and away. `land/airfield` and `land/groundplan` are Avalon: runway size, lamps and concrete ends as Airservices gives them; Flinders Peak where and as high as it is; taxiways, aprons, terminal and hangar outlines, shelter belts, freeway, towns, ponds and Corio Bay read by eye off OpenStreetMap (© OpenStreetMap contributors, ODbL), good to about ten metres on the field and fifty or more beyond. Colours were judged against aerial photographs. The hills' shape, the farms' pattern and all wear are by eye. The runway and aprons have rubber, cracks run with bitumen, patches, oil, rain marks and chipped paint, and shine a little where wheels have polished them. `programs/avalon_photo` shows it with nobody flying. `air/takeoff` reckons the run from published weight (empty, full internal fuel and a supposed 110 kg for the pilot) and thrust, with textbook lift and drag and supposed constants: she flies after about 490 m and 10 s. That is a pace for a film, not performance data. The later two shots are flown by hand, not reckoned. Her undercarriage is by eye.

![Breaking over the showground](images/lightning-airshow.jpg)

![Avalon dressed for the show](images/avalon-airshow.jpg)

![The You Yangs from the crowd](images/avalon-you-yangs.jpg)

![The car park](images/avalon-car-park.jpg)

![Portable toilets, doors open](images/portaloos.jpg)

**Portable toilets** (`land/portaloo`): a part to reuse. `portaloo(colour)` gives a body with its fittings inside and a door on a hinge; `set_in` stands one anywhere, facing any way, its door as far open as wanted, or the door can be hung as a moving flap.

**At the airshow** (`programs/airshow_film`): twelve shots: the car park filling, then a display. Take-off, quick climb, high-alpha half Cuban eight, high-speed pass, minimum-radius turn, slow pass, pedal turn, opposing rolls, tactical pitch and a rolling climb: names from the US Air Force F-35A demonstration team's published routine, how each is flown by eye. `air/pose` turns her about her own axes from a short script. Flaps and tailplanes move; vapour gathers over her wings, at their tips, and in a collar at high speed, all by eye. `land/showground` dresses the field: about 4,600 people at the fence and thousands more in the stands and among the aircraft, chalets, halls, a big wheel, cars, and nine parked aircraft from the RAAF fleet here. Behind it is the temporary car park, thousands of cars parked as people park, with marshals, bunting, portable lights and toilets, a few coming and going, and the queue out to Pousties Road, round by Avalon Road, and both ways on the Princes Freeway. It stands on and round the old aprons east of the taxiway; where things stand within it, and the tower, are supposed. `Heaven.keep()` remembers each patch of sky once worked out, which made films several times faster to draw.

Outward shape and ordinary level flight only, from published figures; [SCOPE.md](SCOPE.md) says what is left out. The wing's chords are not guessed: given the published span and area and the two sweeps, only one answer fits. The skin that is drawn is the skin that is measured for drag.

| | Published | Model | |
|---|---|---|---|
| Top speed at 11 km | Mach 1.6 ([RAAF](https://www.airforce.gov.au/node/112)) | **1.13** (1.10 to 1.56) | **Does not agree.** See below |
| Range on internal fuel | 2,200 km (RAAF) | 4,270 km | A straight cruise with 10% of the fuel kept. The published figure is a minimum, for a military profile that is not described |
| Thrust with afterburner | 40,000 lb (RAAF, Lockheed Martin); 43,000 lb (U.S. Air Force) | both kept | Unexplained by either source |
| Internal fuel | 8,278 kg (RAAF); 18,498 lb, 8,391 kg (U.S. Air Force) | both kept | |

**The top speed is wrong, and has not been tuned to look right.** Skin friction comes from flight tests of three earlier fighters, and the wave drag allowance was fixed before the answer was seen. For Mach 1.6 to come out, waves would have to cost 1.5 times the ideal body's, where 1.8 to 2.6 was allowed. The same method was then tried on the F/A-18F, also published at Mach 1.6 ([RAAF](https://www.airforce.gov.au/aircraft/18f-super-hornet)), and gave 1.85: too fast, not too slow. So the method is not simply harsh. The likelier fault is that the F-35A is drawn too stout: her girth, by eye, is 6.5 m2 against the Hornet's 4.9. Until a published supersonic example is reproduced, nothing this model says above Mach 1 should be relied on.

## Horses

Grown from breed, age and size: see [HORSES.md](HORSES.md).

## The airlines and their airports

![Every airliner, to one scale](images/liners.jpg)

**Twenty-five types, 592 aircraft** (`civil/airliners`): what Qantas, QantasLink, Jetstar, Virgin Australia, Alliance and Rex fly, freighters included, and the A350-1000ULR that Qantas has on order. The count is of fleets, not of what is flying: only 30 of Rex's 57 Saabs were active in September. Each type is one line of published figures and one row of 43 numbers. The body, wing, tail and wheels follow from those, so another type is a few minutes' work. Every one stands on her own wheels, with as many as the real one has.

![A 787-9](images/787.jpg)

![A Dash 8-400](images/dash-8.jpg)

![An A380 from below](images/a380.jpg)

**No airline's name, colours, badge or registration is drawn.** The tail colours are this library's own.

**Eleven airports** (`civil/airports`): Sydney, Melbourne, Brisbane, Perth, Adelaide, Gold Coast, Cairns, Canberra, Hobart, Darwin and Western Sydney.

![Sydney, the international terminal](images/sydney-apron.jpg)

![Melbourne](images/melbourne.jpg)

- **`land/airport`** makes an airport from a short list: runways by their ends, then taxiways, aprons, buildings, water and woods. It draws them with Avalon's paint, rubber, cracks and patches, at any heading, and puts out the lamps.
- **Stands find themselves.** Aircraft park nose in along the glass wherever the whole of one fits on the apron, clear of walls and of one another.
- **Runway ends** are surveyed positions (OurAirports). **Taxiways, aprons, buildings and shore were read by eye** off OpenStreetMap, good to about ten to twenty metres. Heights of buildings are supposed, as is everything about how they look.

| | Published | Foretold | |
|---|---|---|---|
| 737-8 MAX | 6,480 km | 7,660 | 18% long |
| A220-300 | 6,300 km | 7,508 | 19% long |
| A350-1000 | 16,700 km | 15,819 | 5% short |

`civil/cruise` foretells range on a full tank from the drawn surface and published weights. Its constants were fixed before the answers were seen and have not been changed. It leaves out the rise of drag near the speed of sound, climbing, and what passengers do to the fuel that can be carried; that all three would shorten the first two is likely, and not shown. Only these three types have been tried.

**Not done:** cabins, flight decks, doors that open, flaps and other moving surfaces, aerobridges, control towers, terminals' real architecture, slopes and hills, taxiway names, stands' real places and numbers. The wide bodies share the 737's nose, scaled. Darwin and Canberra are shown without their military sides, on purpose.

## Helicopters of the Army

![UH-60M Black Hawk](images/black-hawk.jpg)

![CH-47F Chinook](images/chinook.jpg)

![AH-64E Apache](images/apache.jpg)

Black Hawk, Chinook and Apache, at 55 m/s. Body length, rotor diameter and length with rotors turning are drawn to published figures and checked. The rotors are worked out first and drawn from the answer: the blades cone up until lift and rotation balance, are pitched to carry her weight, and the disc leans forward to pull against her drag. All are drawn unarmed.

| | Measured or published | Model | |
|---|---|---|---|
| NASA's model rotor, thrust at 8 degrees of pitch | 0.00459 | 0.00519 | 13% high |
| The same at 12 degrees | 0.00796 | 0.00914 | 15% high |
| Black Hawk, 9,979 kg, highest hover clear of the ground | 1,890 m (export version, [Sikorsky](https://lockheedmartin.com/content/dam/lockheed-martin/rms/documents/black-hawk/9221_S-70_Brochure_2024_web.pdf)). [Army Recognition](https://www.armyrecognition.com/military-products/air/helicopters/transport-helicopters/uh-60m-black-hawk) prints 1,832 m for the UH-60M | 1,900 m | Partly luck: what gears and tail rotor take was supposed |
| Black Hawk, power at the rotor to hover there at sea level | | 1,939 kW of 2,974 in the engines | |
| Speed of least power | | about 40 m/s, 939 kW | |

The first version was 30% high on NASA's rotor. It lacked the usual allowance of 15% for downwash that is not even; with that textbook figure the error halved. It has not been adjusted further. NASA's two figures were read through a page summary of a poor scan and should be checked against the report itself. **Supposed, not published:** rotor speeds, blade chords, twist and inertia, and the drag of the bodies. **Left out:** the change of blade pitch round the disc is worked out but not drawn, the blades do not bend, and the tail rotor is a shape without physics.

## Vehicles of the Army

![Bushmaster](images/bushmaster.jpg)

![Hawkei](images/hawkei.jpg)

![Boxer](images/boxer.jpg)

![Abrams](images/abrams.jpg)

![Bushmaster at 12 m/s](images/bushmaster-rolling.jpg)

Bushmaster, Hawkei, Boxer and Abrams, fully laden, each standing on its own springs on rutted ground. Every wheel finds the ground beneath it, the body settles where the springs carry its weight, and the tank's track is laid link by link round wheels that have moved.

- **Size:** drawn length, width and height are within 1% and a centimetre of the published figures. Mirrors, aerials and gear that comes off are not counted.
- **Weight:** on rough ground the wheels carry her weight to within a part in ten thousand, and it balances under her centre of gravity.
- **Speed:** the engines have power for 114 to 128 km/h on a level road, more than the published 67 to 115 km/h (makers and trade press, listed in [SOURCES.md](SOURCES.md)). That proves little: governors, gears and transmissions, which are not modelled, hold real vehicles lower, and the Abrams' most of all.
- **Supposed, not published:** axle places except the Bushmaster's, wheel sizes, springs, drag, rolling resistance and the height and place of the centre of gravity.
- **Outside only:** guns and turrets are plain shapes, with nothing inside and no performance. The camouflage has the colours and scale of the Army's, in shapes of its own.
- **Rolling:** all four can be pictured moving at a steady 12 m/s. Each wheel turns by exactly the ground that passes under it, and a check requires that it does not slip. The Abrams' tracks run: each link goes straight along the runs and round the idler and sprocket, and stays within 25 mm of the true line of the track (31 mm is the most its length allows). The camera travels with her, so ground and grass blur. The springs do not move meanwhile.
- **Not yet:** steering, braking, acceleration and bouncing over bumps belong to the physics engine, which is to be built separately.

## Road vehicles

![All eighteen in a car park](images/road-fleet.jpg)

Eighteen kinds, covering the main classes that the national register counts: small hatch, medium sedan, small and medium SUV, electric SUV, four-wheel drive wagon, people mover; dual-cab and tray utes, delivery van; light truck, tipper, semi-trailer, B-double; city buses on diesel, batteries and hydrogen; motorcycle. Campervans, light buses and vehicles that carry no freight (cranes, fire engines) are counted there too and not drawn here: together 212,000 of 22.8 million.

![Dual-cab ute, doors open](images/road-ute-open.jpg)

![Medium SUV](images/road-suv.jpg)

![Battery-electric bus from the footpath side](images/road-electric-bus.jpg)

![Hydrogen bus, her tanks on the roof](images/road-hydrogen-bus.jpg)

![Each kind on the road](images/road-kinds.jpg)

**The glass is glass.** Every window and lamp cover is a clear pane in a hole. Light goes in and out through it, so the cabin, and the country on the far side, are seen by following light and are not painted on. Windows behind the front doors are darkened where such cars usually have it.

**Whose shapes they are.** Keel's own. Each is drawn to the published length, width, height, wheelbase, track and tyres of a vehicle Australians buy (`road/fleet` names it), but no maker's lines, lamps, grille, wheels or badge are copied, so that the library may be used and given away freely. Number plates are blank. **Invented, because no source gives them:** everything between the published figures; cabins; paint colours; the sizes of the tipper, most of the light truck's track widths, all of the two articulated trucks but the regulator's limits; and the hydrogen bus's length, height, weight and power, and how her tanks lie, because her builder's figures could not be found.

**A new car** is one entry in `road/fleet.cap` and one of about 1,400 characters in `road/shapes.cap`.

### What the model says

| | Weight, empty and most | Seen from ahead | Fuel or energy, printed | Foretold | To 100 km/h, printed | Foretold | Power enough for | Up 1 in 20, full | Outer and inner wheel at full lock | Triangles |
|---|---|---|---|---|---|---|---|---|---|---|
| Small hatch | 1400, 1820 kg | 2.2 m2 | 4.0 L/100 km | 3.3 L/100 km | 11.0 s | 8.6 s | 207 km/h | 164 km/h | 29, 40 | 123665 |
| Medium sedan | 1565, 2100 kg | 2.3 m2 | 4.0 L/100 km | 3.4 L/100 km | none | 6.5 s | 254 km/h | 208 km/h | 30, 41 | 129020 |
| Small SUV | 1419, 1799 kg | 2.6 m2 | 7.3 L/100 km | 6.5 L/100 km | none | 8.5 s | 193 km/h | 157 km/h | 29, 40 | 123330 |
| Medium SUV | 1610, 2170 kg | 2.6 m2 | 4.5 L/100 km | 3.9 L/100 km | none | 7.5 s | 216 km/h | 175 km/h | 29, 39 | 128012 |
| Electric SUV | 1921, 2432 kg | 2.7 m2 | 149 Wh/km (another cycle) | 143 Wh/km | 5.9 s | 6.7 s | 282 km/h | 235 km/h | 29, 39 | 126786 |
| Four-wheel drive wagon | 2535, 3150 kg | 3.2 m2 | 7.6 L/100 km | 8.9 L/100 km | none | 10.6 s | 189 km/h | 145 km/h | 29, 39 | 135832 |
| Dual-cab ute | 2155, 3050 kg | 2.9 m2 | 7.1 L/100 km | 8.2 L/100 km | none | 9.1 s | 194 km/h | 149 km/h | 30, 39 | 131733 |
| People mover | 2245, 2970 kg | 3.0 m2 | 6.5 L/100 km | 7.1 L/100 km | none | 9.3 s | 209 km/h | 158 km/h | 33, 45 | 140081 |
| Delivery van | 2225, 3300 kg | 3.4 m2 | 8.0 L/100 km | 8.3 L/100 km | none | 10.6 s | 183 km/h | 133 km/h | 36, 50 | 123184 |
| Tray ute | 2020, 3050 kg | 3.0 m2 | 7.4 L/100 km | 8.2 L/100 km | none | 8.6 s | 188 km/h | 146 km/h | 30, 39 | 95953 |
| Light truck | 2925, 4500 kg | 4.0 m2 | none | not foretold | none | not foretold | 139 km/h | 95 km/h | 33, 48 | 107085 |
| Tipper | 9200, 22500 kg | 6.7 m2 | none | not foretold | none | not foretold | 138 km/h | 51 km/h | 35, 45 | 141925 |
| Semi-trailer | 16500, 42500 kg | 10.3 m2 | none | not foretold | none | not foretold | 150 km/h | 50 km/h | 33, 42 | 260491 |
| B-double | 23500, 62500 kg | 10.3 m2 | none | not foretold | none | not foretold | 143 km/h | 35 km/h | 31, 42 | 346754 |
| City bus | 11500, 19500 kg | 7.5 m2 | none | not foretold | none | not foretold | 143 km/h | 63 km/h | 41, 50 | 158147 |
| Motorcycle | 183, 355 kg | 0.3 m2 | none | not foretold | none | not foretold | not foretold | not foretold | does not apply | 22248 |
| Battery-electric bus | 12000, 19500 kg | 7.8 m2 | 1180 Wh/km (measured, Victoria) | 854 Wh/km | none | not foretold | 134 km/h | 55 km/h | 41, 50 | 160623 |
| Hydrogen bus | 12000, 19500 kg | 7.8 m2 | 6.2 kg/100 km (measured, Victoria) | 5.4 kg/100 km | none | not foretold | 134 km/h | 55 km/h | 41, 50 | 168175 |

Size, weight, tyres and power are as printed, or marked in `road/fleet` as supposed: mostly the tipper's and articulated trucks'. Drag, rolling resistance and weight on each axle are supposed for each vehicle, and efficiency for each kind of engine. All were fixed before any answer was compared. One thing was put right afterwards: the open-road part of the test cycle was 41 m short, which moved the answers by less than 1%. The area seen from ahead is measured from what is drawn.

- **Fuel:** nine printed figures are foretold within 17%, and on average within 1%. The errors have a pattern: hybrids come out 12 to 17% too thrifty, and four of the five diesels 8 to 17% too thirsty. They have not been tuned away.
- **To 100 km/h:** two printed times. The hatch comes out 2.4 s too quick, because a hybrid's quoted power is not there at every speed; the electric SUV 0.8 s too slow, because its tyres are supposed to grip like an ordinary car's.
- **Power enough for** is not a top speed. Makers hold most of these well below it: 201 km/h printed for the electric SUV, 176 for the utes, 114 for the light truck.
- **Victoria's zero-emission buses:** the state's trial measured 1.18 kWh a kilometre, averaged over fifty battery buses of several makes, and 6.2 kg of hydrogen in 100 km for its two hydrogen buses at Footscray. The model gives 0.85 kWh and 5.4 kg: **27% and 12% too low.** It drives the test cycle's town part with fifteen aboard and allows 5 kW for climate and everything else. Real routes, hills, heat and heavier loads are the likely reasons; none has been put in to close the gap. The hydrogen builder's own figure is 4.9 kg. Another pair runs in Geelong. The ten tanks as drawn would hold 33.8 kg by their size, against 30.8 printed.
- **Printed figures that disagree** are noted in `road/fleet`: the hatch's turning circle (10.2 and 11 m), the light truck's (10.2 and 12.4 m), and a turning circle for the medium SUV that is really its radius.

This is a model of each kind. It is not yet a twin in the full sense, which follows one vehicle through its life with that vehicle's own data (stage T5 of [PROGRAMME.md](PROGRAMME.md)). Not for design, repair, loading or any decision about a real vehicle.

## Buildings

![The mosque at Beersheba](images/beersheba-mosque.jpg)

![The town from the south](images/beersheba-town.jpg)

![Inside the mosque](images/beersheba-mosque-inside.jpg)

**Beersheba, half past four on 31 October 1917, before the Light Horse charged.** 200 dwellings and 50 shops, the numbers published for 1914, in blocks of 60 m with streets of 15 m; the mosque, governor's house, government house, school, station, water tower, sheds and garden. The sun stands where it stood. No soldier, horse, trench or weapon is here: this is the ground for that work to stand on. From the direction of the charge the walls facing the riders are in shade, because the sun was behind the town and to the left.

**Every building can be entered.** Each has thick walls, floors, partitions set clear of the windows, open doors, stairs and furniture. A check walks from the street to the middle of all 132 rooms, and up the minaret's winding stair to its gallery, as somebody 400 mm wide and 1.75 m tall. Its first run found 14 buildings of 17 with rooms nobody could reach: plinths that filled the house, beds across doorways, and a 15 mm gap at the head of a stair. They were rebuilt; the check was not relaxed.

![A room upstairs in the governor's house](images/beersheba-governor-room.jpg)

**Its rooms are furnished from [the furniture library](../keel-furniture)**: divans and tray tables in the sitting rooms, desks and pigeonholes in the offices, benches on matting in the school, a counter and shelves in the shops. The pieces are drawn from museum measurements, photographs and descriptions of the time where any were found; [PERIOD.md](../keel-furniture/PERIOD.md) says which are not. No photograph of a furnished room in Beersheba was found, so which piece stood in which room is supposed. `history/furnished.cap` puts them in; the Victorian buildings keep the plainer furniture of `buildings/rooms`.

![The Royal Exhibition Building](images/exhibition-building.jpg)

![Its great hall](images/exhibition-hall.jpg)

![The shot tower at Clifton Hill](images/shot-tower.jpg)

![The lighthouse at Cape Otway](images/cape-otway.jpg)

![Its lamp room](images/cape-otway-lamp.jpg)

![La Trobe's Cottage](images/latrobe-cottage.jpg)

![Its dining room](images/latrobe-dining.jpg)

![The Scots' Church](images/scots-church.jpg)

![Its nave](images/scots-nave.jpg)

![Royal Terrace](images/royal-terrace.jpg)

![Maryborough station](images/maryborough.jpg)

![Its platform](images/maryborough-platform.jpg)

![Up into the dome of the banking chamber](images/bank-dome.jpg)

![Down the middle of the Stick Shed at Murtoa](images/stick-shed-inside.jpg)

![The Stick Shed](images/stick-shed.jpg)

![Anderson's Mill at Smeaton](images/andersons-mill.jpg)

![The floor of its stones](images/mill-stones.jpg)

![The court house at Beechworth](images/beechworth-court.jpg)

![Its courtroom](images/beechworth-courtroom.jpg)

![Port Melbourne town hall](images/port-town-hall.jpg)

![Its great hall](images/port-great-hall.jpg)

![Its library](images/port-library.jpg)

![St Andrew's, Beechworth](images/st-andrews.jpg)

![St Peter's, Carapooee, the Pebble Church](images/st-peters.jpg)

![Its iron roof from within](images/st-peters-inside.jpg)

![Black Lead church, Cambrian Hill](images/black-lead.jpg)

![Houses in Paterson Street](images/paterson-street.jpg)

![Deloraine Terrace](images/deloraine.jpg)

![The school at Lorne, as first built](images/lorne-school.jpg)

![The schoolroom at Faraday](images/faraday-schoolroom.jpg)

![Mac's Hotel, Melbourne](images/macs-hotel.jpg)

![The Steampacket Hotel, Portland](images/steampacket.jpg)

![Tanswell's Commercial Hotel, Beechworth](images/tanswells.jpg)

![Ledcourt Homestead, near Stawell](images/ledcourt.jpg)

![Tyntyndyer, the log house of 1846](images/tyntyndyer.jpg)

![Its larger room](images/tyntyndyer-inside.jpg)

![The grocer's, 175 Stokes Street, Port Melbourne](images/stokes-street.jpg)

![Its shop](images/stokes-shop.jpg)

![The shop and home in King Street, 1850](images/king-street.jpg)

![The chemist's, 13 Brunswick Street, Fitzroy](images/brunswick-street.jpg)

![Omeo post office](images/omeo-post-office.jpg)

![Its counter, under two arches](images/omeo-counter.jpg)

![Walhalla post office](images/walhalla-post-office.jpg)

![The bank at Kyneton, now a museum](images/kyneton-bank.jpg)

![The bank at Wangaratta](images/wangaratta-bank.jpg)

![The bank at Chiltern, as built](images/chiltern-bank.jpg)

![North Melbourne town hall, about 1879](images/north-melbourne.jpg)

![Its council chamber](images/north-melbourne-council.jpg)

![Its iron stair](images/north-melbourne-stair.jpg)

![Malmsbury station](images/malmsbury-station.jpg)

![Wycheproof station](images/wycheproof-station.jpg)

![Queenscliff station's open waiting place](images/queenscliff-waiting.jpg)

![Gordon station](images/gordon-station.jpg)

![Christ Church, Tarraville](images/tarraville.jpg)

![Holy Trinity, Coleraine](images/coleraine.jpg)

![St Andrew's, Skipton](images/skipton.jpg)

![Its gallery](images/skipton-gallery.jpg)

![St John's, Streatham](images/streatham.jpg)

![St Paul's, Clunes, as in 1863](images/clunes.jpg)

![All Saints' Hall, Fitzroy, a church of iron](images/all-saints-hall.jpg)

![Its trusses](images/all-saints-inside.jpg)

![St Patrick's Cathedral](images/st-patricks.jpg)

![Its nave](images/st-patricks-nave.jpg)

![St Paul's Cathedral](images/st-pauls.jpg)

![Its nave](images/st-pauls-nave.jpg)

![The State Library's domed reading room](images/reading-room.jpg)

![Its dome](images/reading-room-dome.jpg)

![The Shrine of Remembrance](images/shrine-of-remembrance.jpg)

![Flinders Street Station](images/flinders-street.jpg)

![Parliament House](images/parliament-house.jpg)

![Melbourne Town Hall](images/melbourne-town-hall.jpg)

![The General Post Office](images/general-post-office.jpg)

![The Old Treasury](images/old-treasury.jpg)

![The State Library](images/state-library.jpg)

![Government House](images/government-house.jpg)

![Princes Bridge](images/princes-bridge.jpg)

![The Royal Arcade](images/royal-arcade.jpg)

![The Manchester Unity Building](images/manchester-unity.jpg)

![The Nicholas Building](images/nicholas-building.jpg)

![The Winfield, left, and the Rialto, from over Collins Street](images/rialto.jpg)

![The Old Melbourne Gaol](images/melbourne-gaol.jpg)

![Luna Park, St Kilda](images/luna-park.jpg)

![The Scenic Railway at the foot of its first drop](images/scenic-railway.jpg)

![Coop's Shot Tower as it stood in 1890](images/coops-shot-tower.jpg)

![The Customs House, Flinders Street](images/customs-house.jpg)

![Its Long Room](images/long-room.jpg)

**The Scenic Railway runs.** `buildings/scenic` lays one closed line twice round a park on a wooden trestle, and lets a train go at the top. Only the length, the greatest height and the top speed are published: 967 m, 16 m and 60 km/h. With the first two right, ours comes to 57.7 km/h on its weight alone, gets round both laps in a little over three minutes with the lift, and never lifts a rider off the seat. The drag of its wheels is supposed, and so is every height between. `programs/ride_film` draws it from the front bench.

**Something is invented in every one of these pictures.** [INVENTED.md](INVENTED.md) says what, building by building, and why.

**The Victorian Heritage Register** has 2,431 entries. Seventy-two are touched, forty-four of them as outlines; [victoria/REGISTER.md](victoria/REGISTER.md) counts them. Thirty-two were described one by one: Luna Park's face, towers and Scenic Railway, Coop's Shot Tower, the Customs House (an outline), the Manchester Unity Building, the Nicholas Building, the Rialto and the Winfield (their outsides), the Old Melbourne Gaol (an outline), Princes Bridge, the Royal Arcade (an outline), St Patrick's Cathedral, St Paul's Cathedral, Parliament House (its outside only), Flinders Street Station, Melbourne Town Hall, the General Post Office, the Old Treasury and Government House (outlines, seen from outside), the State Library's front (an outline) and its domed reading room, the Shrine of Remembrance, the Royal Exhibition Building, the shot tower at Clifton Hill, the lighthouse at Cape Otway, La Trobe's Cottage, the Scots' Church, the banking chamber of the Commercial Bank of Australia, Maryborough railway station, the Stick Shed at Murtoa, Anderson's Mill at Smeaton, Royal Terrace, and the court house from the Beechworth Justice Precinct. Royal Terrace is an outline: no size of it was found published. Nor was any of the court house, whose shape follows a photograph. Somebody can climb the 340 steps of the one tower and walk round the gallery of the other. [victoria/REGISTER.md](victoria/REGISTER.md) says what is done, how, and what it would take to do the rest.

**The town hall of Port Melbourne** is listed by the National Trust and was not found on the Register, so it is not counted there. It is drawn because its published sizes are good enough to test the civic builder: two offices 18 feet wide, a library 62 feet long and four walls of 18 inches make up its 104 feet of front exactly. That the walls are 18 inches is supposed; the sum is why.

| Library | What it does |
|---|---|
| `buildings/fabric` | What walls and roofs look like: cut stone, rubble, limewash, plaster, clay tile, slate, brick, cobbles, weatherboards, logs, split shingles, corrugated iron, pressed metal, concrete, boards, joinery, cement tile, rugs, glass. Every joint is worked out where a ray lands, so a wall of ten thousand stones is two triangles. Looks only: how materials behave belongs to `lane/keel/materials` |
| `buildings/builder` | Walls with real openings: lintel, round, pointed, horseshoe, shallow and circular heads; sashes, grilles, doors, shutters, dressed surrounds. Roofs, parapets, courses, quoins, towers, domes |
| `buildings/rooms` | The inside, laid out to suit the outside: hall, passage, one room, two, or a row of shops; stairs that stand under each other; furniture turned to suit the door, or rooms left empty and listed for another library to furnish |
| `buildings/church` | Churches of one room: length, breadth, eaves, pitch and what is unlike the others make one. Plain front, porch or tower; stone, brick, cobbles or boards; tracery, buttresses, pews and platform; chancels square or many-sided, towers off the middle, broach spires, galleries, iron columns, open porches |
| `buildings/row_house` | Terraces of one or two storeys: patterned brick, iron lace, balconies, parapets and name plates, a middle house that stands forward. The rooms are invented |
| `buildings/passage_house` | One or two storeys about a passage: hotels, homesteads, manses, villas. Hipped, gabled or clipped roofs, dormers, parapets, verandahs of one or two storeys in timber or iron lace, in front or round three sides or four; a passage upstairs that runs through or along the street |
| `buildings/shop_house` | Shops of two storeys with a home behind and over: shop windows, a door set back between splayed sides, pilasters, pediments, parapet or hipped roof, counters and stocked shelves. The home is invented |
| `buildings/office_front` | What makes a house a public building: a porch on columns, and the counters, pigeon-holes and telegraph of a post office. It stands before a house about a passage, which leaves room for it |
| `buildings/station_house` | Country stations: rooms in a row, each with its door on the platform, a ticket hatch, open waiting places, an attached home; gabled, hipped or curved roofs; verandahs leaning on the wall or under gables of their own |
| `buildings/schoolroom` | Schools of one room, with or without porch, bell and fire |
| `buildings/civic` | Public buildings put together from plain bodies: storeys, wings, porches and towers joined by doorways, with pediments, trusses, balustrades, steps, and the furniture of a court, a hall and a library. Openings are given by where they are in the world, not along a wall |
| `buildings/round` | Round towers: walls that taper and still have real openings, stairs that wind up them, floors with a way through |
| `buildings/walk` | Whether a person can get there |
| `buildings/statics` | Will it stand, and by how much |
| `buildings/strength` | Whether it bears its loads: weights, wind on towers, the push of arches, beams under a crowd. Every strength and weight is asked of `research/keel-materials` |
| `render/estate` | One model for many buildings |
| `render/indoors` | Takes the grain out of a picture of a room, where light is faint |
| `buildings/no_buildings`, `land/no_airfield` | Stand-ins for programs at the compiler's limit of 250,000 parts that draw neither |
| `science/sun` | Where the sun stood, any place and minute |

### Faster

| Beersheba before its rooms were added, 451 things of 23 kinds | One model each | Every triangle written out |
|---|---|---|
| Triangles kept | 128,010 | 1,364,647 |
| Made ready | 1.07 s | 10.7 s |
| 600,000 rays, one core | 1.19 s | 1.06 s |

Ten times quicker to make ready and a tenth of the memory, for rays 12% slower. The two agree exactly on 60,000 rays. With rooms the town draws 8.4 million triangles, 3.9 million of them the furniture; 621,132 are kept.

Rooms are traced sooner too. At each surface half the rays that leave it at random are now aimed at a window, chosen by how much light it can send there, and weighed so that the average does not change. For the same grain that took a half to two thirds of the time in three of four rooms tried, and 96% of it in the great hall of the Exhibition Building, which has too many windows to choose among cheaply. `programs/light_checks.cap long` measures it.

The light in a room is then cleaned apart from the colours of things, so boards, carpets and patches of sun stay sharp. The nave and the dining room now take 24 rays a point instead of 40, and about half the time. The old way of cleaning rounded down at every pass, which does not matter in daylight but made faint rooms darker and yellower than they are; that is mended for rooms. The short form of `light_checks` tests that a plain room is as bright either way, and that cleaning loses none of its three colours by more than 8%. Pictures out of doors are the same to the last bit.

### Experiments

`programs/experiments.cap`. Masonry is taken as blocks that neither crush nor slide, with joints that cannot pull (Heyman, *The Stone Skeleton*). The weight of the stone then cancels, so nothing had to be supposed about it.

| | Result |
|---|---|
| Thinnest half circle that stands | 0.10749 of its radius. Milankovitch (1907): 0.1075 |
| Porch of the governor's house, last pier, with nothing beyond it to push back | Falls at 500 mm wide, stands at 700. Built about 1,000 to 1,500, judged from photographs |
| Arches under the mosque's dome, 6.8 m | Would stand with a ring 196 mm deep; drawn with 620 |
| The minaret | Starts to turn about its foot under a steady sideways push of 0.18 of its weight |

**With the materials library.** `buildings/strength` holds no strengths. It asks [the materials library](../keel-materials) for each by name, so when a figure there is replaced by a better one these answers follow. Beside each answer the program prints what it rests on: published figures, ASSUMED ones, or another material's standing in. If a figure is missing it gives no answer.

| | Material | Result | Rests on |
|---|---|---|---|
| Shot tower, 1,057 tonnes | Brickwork in lime mortar | Pressed at its foot to 15% of what crushes it. A steady wind lifts its edge at 196 km/h, cracks the bond at 219, turns it over at 315 | Its density is ASSUMED from brickwork in cement and lime |
| Lighthouse, 392 tonnes | Sandstone (Berea), no bond counted | Pressed to 0.5%. Edge lifts at 485 km/h | Published, for another quarry's stone |
| Minaret, 272 tonnes | Limestone (Salem), no bond counted | Pressed to 0.9%. Edge lifts at 222 km/h, turns over at 369, 9 m up | Published, for another quarry's stone |
| Scots' Church, tower and spire, 732 tonnes | Sandstone (Berea), no bond counted | Pressed to 1.2%. The tip of the spire is the weak place: its edge lifts at 113 km/h, 61 m up, and it turns over at 197. The tip's stone is supposed 118 mm thick | Published, for another quarry's stone |
| Royal Terrace, a window's lintel | Bluestone (Lara), wet | Breaks under a wall 48 m high; three storeys are 12.7 m | Published |
| Governor's porch | Limestone (Salem) | Pushes outwards with 44 kN a foot; the last pier slides only if stone grips stone less than 0.13. It grips 0.67 | The grip is ASSUMED |
| Gallery beams, 240 by 380 mm | Baltic pine, Oregon, red gum | Small clear pieces would break under 20 to 23 kPa. A real beam of Baltic pine, with a 40 mm knot and grain sloping 1 in 12, breaks under 11, and under 6 if the load stays ten years. A packed crowd is 5 kPa, and sags it 23 to 30 mm | Published, with the rules of ASTM D 245 and the Wood Handbook. The knot and the slope are supposed |
| Maryborough's clock tower, 258 tonnes without its spire | Brickwork in cement and lime | Pressed to 2.3%. Edge lifts at 276 km/h | Published |
| Anderson's Mill, chimney above its base, 60 tonnes | Brickwork in lime mortar | Pressed to 5.2%. Edge lifts at 140 km/h, cracks at 184, turns over at 240 | Its density is ASSUMED |
| The Stick Shed, a pole 340 mm thick and 18 m long | Mountain ash, dry | Breaks under 303 kN if free to turn at both ends, 587 if its foot is held fast. One of 5 m bears 2,403 | Published; its thickness is supposed, and knots and bends are left out |
| Maryborough's verandah, one hollow post | Cast iron | Breaks under 720 kN | Published; its size is supposed |

Wind also takes the air's density and a round tower's share of its push from memory of handbooks. It is steady and as strong low down as high up; openings, stairs and swaying are left out.

### What the years do

`programs/old_age.cap` uses the materials library's tools for walls, arches, chimneys and damp. Two methods made apart from each other agree: the thinnest half circle that stands is 10,749 parts in 100,000 of its radius by the line of thrust here and 10,738 by the library's folding, and the wind that cracks a plain round tower is 253 km/h by both.

| Question | Answer | Rests on |
|---|---|---|
| Damp in a brick wall 457 mm thick, on ground that is always wet, open to the air | Stands about 1.0 m high, most of it within two months | How hard it draws and how fast it dries: ASSUMED |
| The same, sealed with paint or cement on both faces | Climbs to about 3.8 m | That sealing leaves it drying a twentieth as fast: a guess |
| A parapet like Paterson Street's, 1.26 m high and 300 mm thick | Falls in a steady wind of 264 km/h with sound joints, 183 with 40 mm washed out of each side, 127 if its mortar holds nothing | Thickness and height invented; lime brickwork, published |
| The same, 2.21 m high | 145, 100 and 89 km/h: height costs far more than age | The same |
| Port Melbourne's loggia, one arch, loaded until it falls | 15.4 tonnes at the crown, 4.7 a quarter of the way along | Ring supposed 340 mm; brickwork, published |

### Roofs

`programs/roofs.cap`, on the materials library's sheets, nails and timbers. The rules for a curved sheet are Timoshenko and Gere's for an arch that bows, and the plain sum for one loaded on one half; each is first checked against a case worked by hand.

| Question | Answer | Rests on |
|---|---|---|
| What wind lifts a verandah's iron off its battens? | 326 km/h with new nails; 165 when they have worked loose; 635 with screws; 33 if it is only laid there | Iron 0.8 mm thick, a 4 mm nail at every third wave, and wind lifting with 1.3 of its pressure: all ASSUMED. Other fixings may go sooner |
| What does curved iron bear, sprung 5.2 m from wall to wall as at Gordon? | About 2.0 kPa; laid flat, 0.3 | Size invented; that nothing holds it from below is not known |
| What brings down a truss of the iron hall in Fitzroy? | Its joint: one 20 mm bolt gives at 4.7 tonnes, where the timbers would take over 100 | Sizes supposed; how it was joined not found |

These are answers about the shapes drawn here, whose thicknesses are mostly supposed. **They say nothing about the safety of the real buildings.** Domes are cut into slices and no hoop is counted on (Heyman): the thinnest half round one comes out at 0.0428 of its radius, where he gives 0.042. One of the mosque's kind would need 326 mm of stone. Mortar's stiffness, Barrabool stone, Hawthorn brick, clay tile and old concrete are not in the materials library yet.

### Limits

- Beersheba's sizes are supposed except those in SOURCES.md; its room plans, how its rooms are furnished and the bearing of its streets are supposed altogether. Houses are of eight invented kinds, and which stood where is not known.
- Buildings turn only by quarter turns.
- Interiors need many samples: with 24 rays a point plain walls are faintly mottled, and thin dark lines at edges are dotted.
- Trees are gums with leaves too large close to. Nobody is about, and no glass is broken.
- The ground beyond the town is invented; the wadi and Tel el Saba are not there. A pale strip shows on the horizon at the left of the view from the plain.

## The twin on trial

![Estimate against truth](images/twin.jpg)

A synthetic ship sends a report every ten minutes for 180 days. Some are lost, late, repeated, wild or stuck. Her hull fouls, and on day 100 it is cleaned without the twin being told.

| 24 voyages not used in setting it up, four hull forms | |
|---|---|
| Truth inside two standard deviations | 97.3% of 4,166 days (lowest form, Arafura: 91%) |
| Mean error | 2.0% of clean friction |
| Unannounced cleanings noticed | 24 of 24 |
| False alarms before the cleaning | 1 |

It reads about two points low, because the hull is already fouling in the week taken as its baseline. That is inside the stated doubt but it is a bias. The first version was worse: 4.5 points low and sure of itself, with the truth inside its band on 4 days in 174.

## Pictures

![An Anzac class frigate in a rough sea](images/anzac-rough.jpg)

![All nine classes in a rough sea](images/navy-rough.jpg)

![Rain](images/anzac-rain.jpg)

![An Anzac class frigate, before and after](images/anzac-before-after.jpg)

![Hobart, before and after](images/hobart-before-after.jpg)

![Canberra, before and after](images/canberra-before-after.jpg)

![Hobart's bridge and side](images/hobart-close.jpg)

![Anzac's bridge, boats and side](images/anzac-close.jpg)

![All nine classes](images/navy-nine.jpg)

![Hobart from above her quarter](images/hobart-wake.jpg)

Each class was set beside published photographs and its upperworks drawn again. The photographs were looked at and are not kept here; [SOURCES.md](SOURCES.md) says where they are. Supply's bridge had been drawn at the wrong end of the ship.

These are calculated by following light: 40 samples a pixel, then cleaned (`render/clean`); the "before" halves are 40 samples as they fell. Nothing is painted in afterwards, and no photograph or texture is used.

**From #1219, carried from C and GLSL into Capstan:** the wave spectrum, water colour, wake, atmosphere, clouds, painted steel with its plates, rust and weed line, and the film response. Its people and meshes were Capstan already. **New here:** the ray tree, the tracing, a sea with height that hides and is hidden, the fittings, the spray.

**Small things.** Enlarged photographs of *Hobart*, *Sydney*, *Warramunga* and *Ballarat* showed that a warship gets her size from thousands of things as big as a person, and that her side is not one curve. So the plating may now fold (`folded`): it leans out as far as the fold and stands up, or leans in, above it, and the two parts take the light differently. On *Hobart* the fold is at the deck; on *Anzac* it runs along the side and climbs to the bow. Openings in the side have a real space behind them (`gap`). Rust runs, plate lines, salt and the marks of tugs are in the paint; doors, ladders, pipes, wires, cranes, rafts and marks are `yard/trappings`. *Hobart* and *Anzac* are placed from their photographs; the other seven have the same kit, set out by us.

**Taken as the real ones are.** Set beside published photographs, the first pictures had truer shapes and still looked like models. The photographs are taken from well above the water and far off with a long lens, so a ship lies dark and solid against deep blue sea; ours were low, close and wide, with the sun behind the camera. `photo` now stands about four lengths off and a quarter of a length up. The paint is darker, and the sun is ahead of the beam so that faces part from each other. `bite` gives a camera's harder tones and `bluer_heaven` a horizon that is blue, not cream; both are set by eye. Waves keep their height to 14 km (`waves`), and low over the water a wave's face is counted as often as it is square to the eye, which is why a real sea stays dark to the horizon. Other programs leave all of these off, so their pictures do not change. The "before" halves are from the old place, since that was half of what was wrong.

**Not yet photographs.** What still gives them away: from a few metres off, seams in the bulwark and facets in the painted numbers show; which door or pipe stands where is mostly our choice; boats and cranes are simple; spray too thin; no smoke or birds; glass with nothing behind it; The hulls are the calculated ones, and the folds are laid on them by eye. *Canberra* has no fold at the bow, and *Arafura*'s height is a guess. Only Hobart, Anzac, Arafura and Huon have people on their bridge wings. The whitecap, peaked-crest, bow-wave and wake shapes are made to look right and are not calculated from the hull.

A ship's picture takes about three minutes on one core. Rays go at about 1.5 million a second on one core against 21,000 triangles.

### Faster, by measurement

One small picture of the F-35A was traced with 500 samples and taken as the truth. Error is the root mean square difference from it, in grey levels out of 255, below the sky.

| | Error |
|---|---|
| 16 samples | 8.8 |
| 16 samples, cleaned | 4.2 |
| 32 samples, cleaned | 3.7 |
| 72 samples, not cleaned | 2.9 |

Cleaning takes about 3 to 5 s for a full-size picture, against one to four minutes of tracing. It is a good trade for smooth surfaces and not a free one: 72 plain samples are still truer, mostly in the small waves. Making the sky and tables ready fell from about 4.7 s to 3.1 s. Times on this shared machine vary by 40% from run to run, so no smaller gain is claimed.

Light that reaches a surface by way of a chance flash off glass or steel is now held to a limit. It takes out white specks at the cost of losing some of the brightest reflected light. The errors in the table were measured before that change.

## Getting in

Somebody opens the door and gets in, in `programs/boarding_film.cap`. `ffmpeg`, outside the product, joins the frames. `programs/boarding_poses.cap` writes the same movement down as numbers, every joint in every frame, for whoever cuts the clothes.

![Into the Black Hawk by a step up, and by sitting on the edge first](images/black-hawk-both-ways.jpg)

![Into the Hawkei](images/hawkei-getting-in.jpg)

**Who they are.** Head, neck and hands are those of the people of [Keel's athletes](../keel-athletes/README.md), each with a face, skin and marks of their own. That library and this one are together too big for one program, so `people/written_down NUMBER FINE` makes somebody once and writes `person.csv`; put beside the film, it is read by `land/somebody` and carried by the boarding's bones. The rest is under the uniform, and there the body is still #1219's, which the cloth is hung on and the checks of reach and touching were made with. Her hair is that library's, one strand in eight and each drawn wider, put up in a bun that shows below a hat or helmet. Not done yet: fingers that close on what they hold, and the body under the uniform. The boardings suit the sizes of the newer bodies too (`boarder` 8 to 15 in `land/boarding`), and wait for uniforms that fit them.

**Newer people in uniform, part of the way in.** One of them, 186 cm tall, has been dressed at nineteen moments: Army 4A for both ways into the Black Hawk, Army 4B and a helmet for the Hawkei, a flying suit and a padded helmet for the PC-21. The clothes are cut and draped by `research/keel-cloth` on somebody of `research/keel-athletes`, skin and boots included. The two libraries meet only in tables of whole numbers: `programs/boarding_poses.cap` writes where the joints are, the clothing library writes the dressed person back, `land/attired` reads that, `programs/attired_photo.cap` draws it and `programs/attired_report.cap` says where they go through anything. A table is 15 MB and none is kept here. These are stills. The clothes are hung afresh for each, so the films still show the older bodies.

![Pulling the Hawkei's door to](images/attired-hawkei.jpg)

![Up into the Black Hawk](images/attired-black-hawk-step.jpg)

![Sitting in first](images/attired-black-hawk-sit.jpg)

![Into the PC-21](images/attired-pc21.jpg)

![A newer person in Army 4B](images/attired-4b.jpg)

**The crews on the warships' decks** are the people every Keel program shares, and nothing of them is made here. `people/on_feet` asks the shared rules for people on their feet how somebody stands, walks or looks out at one moment; `people/navy_dress` puts together what sailors wear from the shared clothes, and `people/on_deck` dresses them in it and writes them down whole; `sh research/keel-twin/people/company.sh` does it for twenty different people, about five minutes each on one core. Copy `crew0.csv` and the rest from `build/company` to where `photo` is run: `yard/aboard` reads them and `navy/stations` says where each is wanted. Run `company.sh` again after the shared people have been changed, and every ship has the new ones. Without them the decks are empty, and it says so. Each is a still, so for a film they would have to be made again or carried by their bones. They wear what the Navy's Uniform Instructions of June 2025 and photographs taken aboard show: grey camouflage working dress with silver tape on the sleeves, a grey T-shirt, black boots and a navy blue cap; a black jacket and beanie for the cold; and on a flight deck long-sleeved jerseys, taped vests and helmets with ear cups, blue for those who chock and lash aircraft, yellow for those who direct them, white for those in charge, and red vests over working dress. What white and red mean is our reading. The camouflage is a pattern of ours in the same greys, not the issued one, and there is no badge, name, rank, crest or lettering on anybody. `OnDeck.wears` asks for a dress, and nobody in a flight deck's colours is put anywhere else. Wet weather clothing is not made, since nobody is out on deck in rain. `photo` views 3 and 8 stand close to them, on the foredeck and the flight deck. `sure_footed` puts everybody's feet on the deck as it is drawn and moves whoever would stand inside something; `programs/draw_checks` requires both of all nine classes.

![People on an Anzac class frigate's foredeck](images/anzac-crew.jpg)

![People on Canberra's flight deck](images/canberra-crew.jpg)

| | What opens | How they get in |
|---|---|---|
| Hawkei | Driver's door, on a hinge | Up on the step, under the roof, onto the seat, and pull the door shut |
| UH-60M, stepping up | Cabin door, sliding | Both hands on the door to walk it back; a hold on the frame, one long leg up to the floor, off the back foot and in; back to the seat, and sit |
| UH-60M, sitting first | The same | Sit on the edge of the floor, swing the legs in, a hand on the front of the seat, and push up on to it |
| PC-21 | Canopy, hinged along the far side | Fold-out step, wing, lift the canopy, toe step, sill, stand on the seat, and down |
| CH-47F | Tail ramp | Walk over the grass, up the ramp and along the cabin |

Their windows are real openings with clear glass in them, so light comes in and you can see through: the Hawkei's, Black Hawk's, Chinook's and PC-21's. The other vehicles and aircraft still have dark painted panes.

The Hawkei's bonnet also opens (`land_photo ... bonnet`): it lifts from the front on two struts, wings and lamps with it, over the engine.

![The Hawkei with her bonnet up](images/hawkei-bonnet.jpg)

![The PC-21 opened up](images/pc-21-open.jpg)

![Getting into the PC-21](images/pc-21-getting-in.jpg)

Eight people of different builds, 158 to 186 cm booted, do each of the five. The checks hold them to: a palm that stays within 25 mm of what it holds; no leg stretched; a standing foot that does not slide; always a foot down; a head that clears the door frame; and no hand moving faster than 2.5 m/s past the head. Nobody may walk through anything (`land/touching`): lines along every limb, the trunk and the head, and round the boots and hands, are tested against every surface of the machine and its moving door, twenty times a second. The same test must notice them when the door is kept shut.

Boots and hands were left out of that test at first, and a boot went through the foot of the Hawkei's door. They are in it now. `programs/touching_report.cap` also makes a separate, slower test of the body as it is drawn, every edge of it, ten times a second, and is run by hand. Both leave out soft seats under whoever sits on them, dangling hair, and a hand on what it holds; the second also leaves out the soles, which rest on things. Feet tilt to a slope, such as a ramp or a wing. Fingers do not close.

**Could a real person do it?** Not the first way into the Black Hawk: David saw that nobody's leg lifts like that. Measured, her hip bent 154 degrees, and her weight hung 304 mm past anything that held it. `land/able` now measures both, against the joint ranges the US Centers for Disease Control found in healthy adults (hip 130 degrees, knee 137), and both ways in keep inside them for all eight people. While somebody steps up or gets off the floor their weight may be up to 450 mm past what is under them, hanging from a hand on something fixed or, for up to 0.6 s, carried by the push that started it; those two figures are ours. How hard anybody has to push or pull is **not** worked out. The Hawkei had the same fault (hips to 147 degrees, knees to 151) and is put right. The PC-21 took longest: its knees first folded to 175 degrees, and whoever let themselves down into the seat had nothing to hold. Now the heel comes up for the push off the ground, a hand takes the canopy on the way up the step, both hands take the cockpit's edges on the way down, and all eight stay inside the limits (hip 129 degrees at most, knee 137, a leg 45 out to the side). The tallest and the smallest are right at them, so a taller or smaller person may not manage this way in.

No openly published account of how passengers climb into a UH-60 was found, and the photographs of it could not be opened. Both ways are what fits a floor 680 mm up with no step; nothing found says that people stand on the wheel's leg, so nobody does.

### Every door of a car, and its boot

Seventeen of the eighteen road vehicles open up (the motorcycle has nothing to open): front and rear doors on hinges, the people mover's and the van's sliding side doors, tailgates, a boot lid, bonnets, the utes' tails, truck cabs, a bus's gliding doors, and the trailers' and tipper's own. `Motor.door`, `sliding`, `tailgate`, `bootlid`, `bonnet`, `tail_drop` and `gliding` each ask for one in a line, and `programs/road_checks` opens every one a step at a time and looks for metal going through metal.

People use them, in and out:

| | File | What they do |
|---|---|---|
| Car doors, hinged or sliding | `land/kerbside` | Take the handle, step back as it swings, a foot in, head under the roof edge with the neck bent, sit, the other foot, and pull it shut |
| Boots, tailgates, bonnets, a van's side door | `land/lids` | Lift by the edge, step back as it passes the face, let the struts finish; then draw it down and press it home |
| Truck cabs | `land/climb` | Climb the treads by the two grab tubes, open the door ahead of them, and in |
| Buses | `land/walk_on` | Up the step, one door leaf or the other, and out by the same |

`by_way(vehicle, footing, leaf, ...)` picks the right one, and `way_in` adds the few centimetres that suit that door. Those come from a search (`programs/kerbside_find`, written to `road/ways.cap`): the movement is the same for all cars, and up to 35 places in it shift by at most 420 mm until eight people from 158 to 187 cm fit. Where one of the eight does not fit the way the others go, `own_way_` holds a way of their own. Nobody was measured or filmed for it. Getting out is getting in run backwards, except on buses.

The people are those of [Keel's athletes](../keel-athletes/README.md), from head to foot, in their own clothes: `programs/kerbside_poses` writes the joints, `people/carried` poses one of them by the shared classes and writes the result down, and `programs/kerbside_photo` draws it. Nothing of them is copied here, so they improve as those classes do. A body takes minutes to make and its movement a second: `people/carried NUMBER 1 ...` writes the movement again for a body that is there already.

A hand with far to go has more time: `slower` in `land/boarding` runs the clock slower for a while, for the whole person and the door together, so that no path changes. Stretching the moments of each limb by itself had put boots and doors out of step.

`programs/kerbside_checks` holds all eight, at every door, to the same limits as the boardings above. **152 of its 153 checks pass and one fails**: at the four-wheel drive wagon's bonnet the shortest, 158 cm, is 52 mm short of the edge, which stands 1.78 m above the road when it is open. Standing on their toes would do it, and nobody here stands on their toes yet. The limits were not loosened to hide it, so `check.sh` reports it. Nobody works the trailers' doors or the tipper's tail gate yet.

![Sixteen people at the doors, boots and bonnets of cars, utes, a van, trucks and buses](images/at-the-doors.jpg)

Sixteen different people, each made by the shared classes. A body of theirs differs a little from the one the joints were worked out for, and a real one's limits are kept, so a wrist or an ankle can be up to 62 mm from where the joints had it. They stand with their knees a little bent, and their clothes are carried by the body and do not crease as they sit.

### Uniforms

![Getting in, in uniform](images/crew-in-uniform.jpg)

They wear #1225's uniforms, which are cut to each person, hung on them, and worked out as cloth every hundredth of a second (`land/dressed`, `army/dress`): Army field dress for the Hawkei, the same with a helmet for the Black Hawk, working dress for the Chinook, and Air Force flying dress for the PC-21. Which order goes with which machine is our choice. There are no badges, the camouflage is that library's own and not the issued pattern, and the pilot's helmet is a plain round one. `programs/worn_report.cap` tests the clothes as drawn against the machine, by hand.

An ankle gives about 25 degrees either way; past that the foot turns with the shin, and a boot's shaft always follows it. At first feet stayed level whatever the leg did, and a boot could be seen standing by itself.

Bare cloth simulation did not survive a deep climb. Trousers are pinned to the body down to mid-thigh, a flying suit to below the knee, and any point that flies off faster than 9 m/s is laid back where it belongs.

### Wheels

![The Black Hawk's left main wheel](images/black-hawk-wheel.jpg)

Tyres on the three helicopters are the published sizes: 26x10.0-11 on the Black Hawk with a 17.5 by 6.3 inch tail wheel, and 8.50-10 on the Chinook and Apache with 5.00-4 at the Apache's tail. Goodyear's data gives 10.85 inches from axle to ground under load for the first; the others are squashed in the same proportion. Rims, brakes and legs are of the right kind and drawn by eye. The PC-21's are supposed.

## Wear and dust

![A Black Hawk settling onto dry ground](images/black-hawk-landing.jpg)

Paint wears where it is used (`render/patina`). Edges chip to primer and then to steel; boots scrape steps, sills and floors; hands darken handles; exhaust stains the skin behind it; oil creeps down from gearboxes; rain leaves streaks. A list for each machine says where, by hand. How much is chosen by eye.

Dust follows from what raises it (`land/dust`). A rotor's wind comes from momentum theory: the Black Hawk at 9,979 kg pushes air down at 13.7 m/s, and it runs out along the ground at up to about 23 m/s, well over the 5 m/s supposed to lift dry soil. The Chinook's ramp squeezes out the air beneath it as it lands; boots scuff. The clouds dim what is behind them, catch the sun and throw shadows. Where the dust goes after that is a drawing and not a flow calculation, and the grass does not bend.

## The quick renderer

One processor core, 1360 x 768, four samples where an edge passes. An Anzac, 46,034 triangles with her fittings: 0.12 s to build and weld, 0.53 s for the tables of light, sky and sea, 2.3 s for the picture. The tables are made once for a ship and a wind, then serve every picture.

## Checks

`make native`, then `research/keel-twin/check.sh`. Results on this source:

| Check | Result |
|---|---|
| Holtrop and Mennen's published example (1982) | Total resistance 1,793.4 kN against 1,793.3; every part within the paper's rounding or 0.1% |
| Numbers, units, fleet, reports, trials (`programs/checks.cap`) | 43 pass |
| Visibility, sea, yard, rays and air (`programs/draw_checks.cap`) | 55 pass. The ray tree and the rasteriser, which share no code, differ on 271 of about 58,000 samples. The bow wave has no step above 60 mm in 50; before it was corrected this check found 620. Mean square slope of the sea is 5 to 22% above Cox and Munk's measurements at 5, 7.5 and 10 m/s |
| Vehicles: springs, tracks, size, standing on rough ground (`programs/land_checks.cap`) | 19 pass |
| Aircraft and helicopters: standard atmosphere, curves, measuring, the shapes as drawn, rotors (`programs/air_checks.cap`) | 83 pass, including the length, span and height of all fifteen types, three helicopters, and NASA's hovering rotor (Caradonna and Tung, 1981). A spheroid's surface is measured to 1.5% and its volume to 0.7%. This check found the surface 19% too large before it was corrected |
| Airliners and airports (`programs/civil_checks.cap`, run by `civil_check.sh`) | 160 pass. Every type: published length, span and height within 1 in 100, a wing as deep as her area says, all wheels on the ground and nothing below it. The fleet adds up to the airlines' own totals. Every runway: surveyed ends as far apart as the published length, within 1 in 100, and pointing as numbered, but for Perth's 03/21. Every stand: no two aircraft touch, and each can roll to every runway end without leaving hard ground |
| Whole dressed people read from a table (`programs/attired_checks.cap`) | 7 pass |
| Getting in: eight people, each at two sets of sizes, into a vehicle, two helicopters and a trainer; doors cut and hung; a loaded tyre (`programs/boarding_checks.cap`) | 903 pass |
| Every car door, cab, bus door, boot and bonnet used by eight people (`programs/kerbside_checks.cap`) | 134 pass, **19 fail**: see *Every door of a car, and its boot* |
| Great places on the Victorian register: published sizes, rain, and every room walked to (`programs/great_checks.cap`) | 83 pass |
| Luna Park, Coop's Shot Tower and the Customs House: the same, a train run round the Scenic Railway, and 327 steps climbed (`programs/landmark_checks.cap`) | 18 pass |
| Road vehicles: size, clear sight for the driver, wheels at full lock, springs, doors, the test cycle's own length, hydrogen aboard, fuel against what is printed (`programs/road_checks.cap`) | 99 pass. The buses' energy is printed beside the measured figure and not judged. It found door handles standing too far out, a tipper and a semi-trailer too wide, a ute too low, and a fault in how the test cycle had been entered |
| Buildings: openings, sun, town, shared models, walking, rain (`programs/build_checks.cap`) | 47 pass. The sun is within 0.02 degrees of PyEphem at two places and dates |
| The Victorian buildings against their published sizes, where there are any, walked and rained on, and 56 churches, terraces, houses, shops, stations and schools nobody built, to try the types (`programs/vic_checks.cap`) | 82 pass: every published size within 180 mm, no leaks, every room reached |
| Structure against known answers (`programs/experiments.cap`) | 12 pass, against answers worked by hand or published |
| Programs the compiler must refuse (`refused/`) | 8 of 8, each for the reason given |

Only the native x86-64 route was used. The C back end was not run against it, nothing is proved in HOL, and the repository's full suite was not run. None of this is connected to CI.

## Known faults

- Upperworks are laid out by eye from photographs and are not surveyed: a place or a height may be a metre or two out. What stands on a mast is a plain shape in about the right place.
- Hull lines between the published figures belong to a family of curves, not to the ships.
- In the quick renderer the sea is flat and bow waves are plain strips. In the reference renderer the ship's pitch and heel are set by hand, not by the waves.
- The tracer has no test that it conserves light.
- Aircraft: engines, propellers, cockpits and windows are of the right kind and roughly the right size, not copies. Control surfaces are drawn as lines and do not move. The wing area used is the published one; the extra chord near the body of the larger jets is drawn outside it.
- Vehicles: their shapes between published dimensions follow a few public photographs by eye, and are simpler than the real ones. Edges are sharp but for a weld. Only the Hawkei opens, and only on the driver's side and at the bonnet.
- Cabins, cockpits and the engine bay are generic: the right kind of thing in about the right place. The PC-21's undercarriage and step are supposed. The people wear no seat belts, gloves or headsets.
- Road vehicles: engines under the bonnets are plain covers and boxes. People at the doors wear no seat belts, and nobody has yet been drawn loading a boot. Trailer doors and the tipper's tail gate open, but nobody works them. Trucks and the bus stand still: only the two-axled ones are on springs, and none bends at its coupling. Tyres are not squashed where they bear weight. The road is flat. Sunlight through darkened glass is not dimmed. Indicators and lamps do not light. The shapes are plainer than real cars'.
- Helicopters: windscreens are the right place and not the right shape; engine intakes are plain discs; the crew of the Black Hawk and Chinook are hidden by dark glass.
- Only the F-35A and F/A-18F have been through the flight model.
- The F-35A is drawn by eye between published dimensions. She has no undercarriage, lights or control movement, her panel lines are few and only indicative, her markings are placed by eye, and her pilot is a helmet and shoulders.
- `MAX_FRAME_LINES` is repeated in `programs/sheets.cap` because Shroud's text cannot be used without its layout.

What comes next, and how far there is to go, is in [PROGRAMME.md](PROGRAMME.md).
