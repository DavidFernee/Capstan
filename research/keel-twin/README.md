# Keel digital twins, beginning with the Royal Australian Navy

**Status:** experimental prototype, stacked on #1219. First increments towards gates KS1 and KS2 of [Keel Science](../../docs/KEEL-SCIENCE.md). Not a supported contract.

**Unofficial.** Made from published figures. No part of it is the Navy's, Defence's or a shipbuilder's, and none of them has seen it. Not for navigation, design, stability, maintenance or operations. Read [SCOPE.md](SCOPE.md) before adding anything.

![The fleet to one scale](images/fleet.jpg)

Two things are being built here: **libraries** that make each new twin quicker to make than the last, and **ships** that prove them. All of it is Capstan, compiled by the native compiler. It uses the Capstan mesh, material and noise libraries of #1219 and Shroud's pixels, text and PNG writer. It uses no C host, shader, graphics driver, JavaScript or Python. `check.sh` is a shell script that starts the compiler, because `run()` cannot yet start a program.

## Libraries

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
| `yard/fittings` | Doors, ladders, louvres, lockers, hose stations, cable trays, liferafts, aerials, bitts, scuppers, draught marks and the ensign, put on every ship without asking |
| `yard/crew` | #1219's people aboard, posed by its own bones; spray thrown from the bow; pitch and heel |
| `render/tree`, `render/path` | **The reference renderer.** Follows light as it bounces: sun, sky, plate to plate, ship to sea and back |
| `yard/loft` | Smooth bodies through a few ribs, for anything faired: curves that never overshoot, blended skins, wings and fins from their taper, swellings |
| `render/coats` | Paint laid out on plan, side and underside drawings, that stays on the skin as she turns; clear shells that light goes through; hot metal |
| `air/airframe` | An aircraft from lofted shells, set at any attitude; and its surface, volume and girth measured from what was drawn |
| `air/hangar` | An aircraft described in a few lines: body, wings from their published area, fan engines, propellers, fins, winglets, cabin windows, windscreens, canopies with their crew |
| `air/rotor` | What a rotor does, by blade elements: thrust, power, coning, and the pitch and tilt it needs to carry a weight at a speed |
| `air/whirl` | Rotors and propellers shaped by that physics |
| `air/flight` | The standard atmosphere; drag, thrust, top speed and range in level flight |
| `land/ground` | Open country: rolling, rutted and stony, with grass, gums and far hills. One rule gives the height to the picture, the wheels and the grass |
| `land/ride` | How a vehicle settles on its springs on uneven ground, and how fast her engine can push her |
| `land/running` | Tyres with their lugs, wheels, and tracks laid link by link round their rollers |
| `land/plates` | Bodies of flat welded plate, with windows, doors, bolts, lamps, stowage and tools |
| `rail/stock`, `rail/way`, `rail/halt` | Electric trains with real windows, their track and wires, and stations from one line of a table |
| `render/spin` | Things that turn while the shutter is open, each set to where it was at the instant of each sample. The blur and its shadow are recorded, not painted |
| `render/clean` | Takes the grain out of a picture traced with few samples, keeping edges, paint and waves |
| `render/heaven` | #1219's atmosphere and lit clouds, carried from its shaders into Capstan |
| `render/scene`, `render/light` | The quick renderer: two to three seconds a picture, for sheets and previews |

**A new ship** needs one entry in `navy/fleet.cap` (published figures, each with its source) and one in `navy/ships.cap`: about 400 to 1,000 characters a class. HMAS *Castlemaine* in #1219, modelled by hand and in more detail, took 16,763. The hull that is drawn is the hull that is calculated.

## What the models say

Speeds are foretold from published dimensions and power, with one efficiency (0.65) chosen for every ship before any comparison. None was fitted to the published speed.

| Class | Published, knots | Foretold | |
|---|---|---|---|
| Hobart | 28+ | 28.7 | |
| Anzac | 27 | 27.6 | |
| Canberra | 20+ | 21.7 | Beam over draught just outside the method |
| Evolved Cape | 26 | 24.2 | Outside the method: she is starting to plane |
| Arafura | 20 | 22.3 | 11% high, not explained |
| Huon | 14 | 15.9 | 13% high, not explained |
| Choules | 18 | 19.2 | A ceiling: only total generating power is published |
| Supply, Leeuwin | 20, 14 | none | No driving power published by the Navy |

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

Outward shape and ordinary level flight only, from published figures; [SCOPE.md](SCOPE.md) says what is left out. The wing's chords are not guessed: given the published span and area and the two sweeps, only one answer fits. The skin that is drawn is the skin that is measured for drag.

| | Published | Model | |
|---|---|---|---|
| Top speed at 11 km | Mach 1.6 | **1.13** (1.10 to 1.56) | **Does not agree.** See below |
| Range on internal fuel | over 2,200 km | 4,270 km | A straight cruise with 10% of the fuel kept. The published figure is a minimum, for a military profile that is not described |
| Thrust with afterburner | 40,000 lb (RAAF, Lockheed Martin); 43,000 lb (U.S. Air Force) | both kept | Unexplained by either source |
| Internal fuel | 8,278 kg (RAAF); 18,498 lb, 8,391 kg (U.S. Air Force) | both kept | |

**The top speed is wrong, and has not been tuned to look right.** Skin friction comes from flight tests of three earlier fighters, and the wave drag allowance was fixed before the answer was seen. For Mach 1.6 to come out, waves would have to cost 1.5 times the ideal body's, where 1.8 to 2.6 was allowed. The same method was then tried on the F/A-18F, also published at Mach 1.6, and gave 1.85: too fast, not too slow. So the method is not simply harsh. The likelier fault is that the F-35A is drawn too stout: her girth, by eye, is 6.5 m2 against the Hornet's 4.9. Until a published supersonic example is reproduced, nothing this model says above Mach 1 should be relied on.

## Helicopters of the Army

![UH-60M Black Hawk](images/black-hawk.jpg)

![CH-47F Chinook](images/chinook.jpg)

![AH-64E Apache](images/apache.jpg)

Black Hawk, Chinook and Apache, at 55 m/s. Body length, rotor diameter and length with rotors turning are drawn to published figures and checked. The rotors are worked out first and drawn from the answer: the blades cone up until lift and rotation balance, are pitched to carry her weight, and the disc leans forward to pull against her drag. All are drawn unarmed.

| | Measured or published | Model | |
|---|---|---|---|
| NASA's model rotor, thrust at 8 degrees of pitch | 0.00459 | 0.00519 | 13% high |
| The same at 12 degrees | 0.00796 | 0.00914 | 15% high |
| Black Hawk, 9,979 kg, highest hover clear of the ground | 1,890 m (export version) | 1,900 m | Partly luck: what gears and tail rotor take was supposed |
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
- **Speed:** the engines have power for 114 to 128 km/h on a level road, more than the published 67 to 110 km/h. That proves little: governors, gears and transmissions, which are not modelled, hold real vehicles lower, and the Abrams' most of all.
- **Supposed, not published:** axle places except the Bushmaster's, wheel sizes, springs, drag, rolling resistance and the height and place of the centre of gravity.
- **Outside only:** guns and turrets are plain shapes, with nothing inside and no performance. The camouflage has the colours and scale of the Army's, in shapes of its own.
- **Rolling:** all four can be pictured moving at a steady 12 m/s. Each wheel turns by exactly the ground that passes under it, and a check requires that it does not slip. The Abrams' tracks run: each link goes straight along the runs and round the idler and sprocket, and stays within 25 mm of the true line of the track (31 mm is the most its length allows). The camera travels with her, so ground and grass blur. The springs do not move meanwhile.
- **Not yet:** steering, braking, acceleration and bouncing over bumps belong to the physics engine, which is to be built separately.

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

**Something is invented in every one of these pictures.** [INVENTED.md](INVENTED.md) says what, building by building, and why.

**The Victorian Heritage Register** has 2,431 entries. Fifty-two are touched, thirty-six of them as outlines; [victoria/REGISTER.md](victoria/REGISTER.md) counts them. Eleven were described one by one: the Royal Exhibition Building, the shot tower at Clifton Hill, the lighthouse at Cape Otway, La Trobe's Cottage, the Scots' Church, the banking chamber of the Commercial Bank of Australia, Maryborough railway station, the Stick Shed at Murtoa, Anderson's Mill at Smeaton, Royal Terrace, and the court house from the Beechworth Justice Precinct. Royal Terrace is an outline: no size of it was found published. Nor was any of the court house, whose shape follows a photograph. Somebody can climb the 340 steps of the one tower and walk round the gallery of the other. [victoria/REGISTER.md](victoria/REGISTER.md) says what is done, how, and what it would take to do the rest.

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

## Trains and stations of Melbourne

![X'Trapolis 2.0](images/rail-xt2.jpg)

![Through the platform screens at Town Hall](images/rail-townhall.jpg)

**The five types of electric train in service in December 2026, and all 227 stations** of the metropolitan railway. The two are not equally true, so read this before believing a picture.

**The trains** are drawn to published figures and checked by rays against the finished shape: length from coupler to coupler, width, height, floor, the order of carriages and the number of seats. Their fronts and colours were matched by eye to photographs.

| | Set, mm | Carriages | Seats | Sets |
|---|---|---|---|---|
| X'Trapolis 100 | 71,680 | 3 | 216 | 211 |
| X'Trapolis 2.0 | 144,350 | 6 | 443 | 50 ordered, few in service |
| High Capacity Metro Train | 160,196 | 7 | 502 | 70 |
| Siemens Nexas | 71,910 | 3 | 216 | 72 |
| Comeng | 71,200 | 3 | 210 | 96 |

**Every window is a hole with clear glass in it.** Behind it are the lining, seats, poles, straps, ceiling lamps and the driver's desk. A check looks through every pane of one side and requires that the ray comes out at the other with nothing but glass in its way.

![Through the windows of an X'Trapolis 100](images/rail-glass.jpg)

![Inside a High Capacity Metro Train](images/rail-inside.jpg)

![Flinders Street from the corner of Swanston Street](images/rail-flinders-corner.jpg)

![Under the clocks](images/rail-flinders-clocks.jpg)

![The clock tower at Elizabeth Street](images/rail-flinders-tower.jpg)

![From the second platform](images/rail-flinders-platform.jpg)

**Flinders Street is the first station drawn as itself.** Its composition follows photographs of 1927 and 2017 and the published descriptions: the arch at 45 degrees to both streets, nine indicator clocks, loggia, pediment, copper domes, the long front, the tower, one platform along the building and five islands. The tower is scaled by its dials, published as 3.35 m across. The rest is good to a tenth at best, and the front's length is supposed; [INVENTED.md](INVENTED.md) says what else is.

**The other 226 stations are types, not surveys.** Each has its own name on its boards, its own level and number of platforms, and one of nine kinds of building. [metro/REGISTER.md](metro/REGISTER.md) lists them all and says which facts were read and which supposed: 127 levels and 185 opening years were read; platforms and buildings were not.

![Flagstaff](images/rail-flagstaff.jpg)

![Hawkstowe](images/rail-hawkstowe.jpg)

![Yarraville](images/rail-yarraville.jpg)

A train's outline is run along all 525 tracks beside platforms and touches nothing. The same outline set 200 mm too wide touches on all of them, which shows that the test can fail; its first version could not, and passed.

**New in the libraries:** `rail/stock` makes a carriage from a table, `rail/way` lays track and wires, `rail/halt` makes a station from one line. In the renderer, a lamp now gives light, stainless steel is a material, rays are aimed at lamps underground, and the grain is taken out of what lies *behind* clear glass. Before that last change a whole pane was smoothed as one surface, and a train behind the screens at Town Hall could not be seen.

![The X'Trapolis 100 at Flinders Street](images/rail-flinders-xt100.jpg)

![The same, from the track](images/rail-flinders-evening.jpg)

**The X'Trapolis 100 is the one train redrawn from a photograph.** Its lacquer mirrors what stands about it and its panels are not quite flat; brake dust lies on it, thickest low down; its glass is tinted; and it stands on ballast laid stone by stone. The other four have the new paint only.

**The film.** `programs/reel.cap` traces a picture every 0.6 to 1.5 seconds of ten shots, with how far off everything in it is. `programs/reel.c` makes the frames between by carrying those points to where the camera and the train have gone; so reflections are slightly out of place in between, and only the traced pictures are exact. `film.sh` does the whole.

**Not here:** Stony Point's diesel railcars (its nine stations are, without wires); signals, points and curves; the City Loop's second level; motion but for one arrival in the film; operators' emblems; any live or recorded data. So this is the shape of a twin and not yet a twin.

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

![An Anzac class frigate off the bow](images/anzac-bow.jpg)

![Closer in](images/anzac-close.jpg)

![Hobart, from the same library and the same view](images/hobart-bow.jpg)

These are calculated by following light, 80 samples a pixel. Nothing is painted in afterwards, and no photograph or texture is used.

**From #1219, carried from C and GLSL into Capstan:** the wave spectrum, water colour, wake, atmosphere, clouds, painted steel with its plates, rust and weed line, and the film response. Its people and meshes were Capstan already. **New here:** the ray tree, the tracing, a sea with height that hides and is hidden, the fittings, the spray.

**Not yet photographs.** What still gives them away: upperworks simpler than any real ship's; foam too even and too white; spray too thin; no smoke, birds or wear on edges; glass with nothing behind it; crew faces and hands welded coarse for distance. Only the Anzac and Hobart classes have had boat bays, bulwarks and hangar doors described. Canberra is bare by comparison and has no crew on her bridge. The whitecap, peaked-crest and bow-wave shapes are made to look right and are not calculated from the hull.

The ships' pictures above were made at 80 samples without cleaning, about four to eight minutes on two cores. Rays go at about 1.5 million a second on one core against 21,000 triangles.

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

## The quick renderer

One processor core, 1360 x 768, four samples where an edge passes. An Anzac, 46,034 triangles with her fittings: 0.12 s to build and weld, 0.53 s for the tables of light, sky and sea, 2.3 s for the picture. The tables are made once for a ship and a wind, then serve every picture.

## Checks

`make native`, then `research/keel-twin/check.sh`. Results on this source:

| Check | Result |
|---|---|
| Holtrop and Mennen's published example (1982) | Total resistance 1,793.4 kN against 1,793.3; every part within the paper's rounding or 0.1% |
| Numbers, units, fleet, reports, trials (`programs/checks.cap`) | 43 pass |
| Visibility, sea, yard, rays and air (`programs/draw_checks.cap`) | 29 pass. The ray tree and the rasteriser, which share no code, differ on 129 of about 53,000 samples. The bow wave has no step above 60 mm in 50; before it was corrected this check found 620. Mean square slope of the sea is 5 to 22% above Cox and Munk's measurements at 5, 7.5 and 10 m/s |
| Vehicles: springs, tracks, size, standing on rough ground (`programs/land_checks.cap`) | 19 pass |
| Aircraft and helicopters: standard atmosphere, curves, measuring, the shapes as drawn, rotors (`programs/air_checks.cap`) | 52 pass, including the length, span and height of all fifteen types, three helicopters, and NASA's hovering rotor (Caradonna and Tung, 1981). A spheroid's surface is measured to 1.5% and its volume to 0.7%. This check found the surface 19% too large before it was corrected |
| Buildings: openings, sun, town, shared models, walking, rain (`programs/build_checks.cap`) | 47 pass. The sun is within 0.02 degrees of PyEphem at two places and dates |
| The Victorian buildings against their published sizes, where there are any, walked and rained on, and 56 churches, terraces, houses, shops, stations and schools nobody built, to try the types (`programs/vic_checks.cap`) | 82 pass: every published size within 180 mm, no leaks, every room reached |
| Structure against known answers (`programs/experiments.cap`) | 12 pass, against answers worked by hand or published |
| Programs the compiler must refuse (`refused/`) | 8 of 8, each for the reason given |

Only the native x86-64 route was used. The C back end was not run against it, nothing is proved in HOL, and the repository's full suite was not run. None of this is connected to CI.

## Known faults

- Upperworks are laid out by eye from general knowledge and are not surveyed. Masts, funnels and the Hobart radar tower are the roughest.
- Hull lines between the published figures belong to a family of curves, not to the ships.
- In the quick renderer the sea is flat and bow waves are plain strips. In the reference renderer the ship's pitch and heel are set by hand, not by the waves.
- The tracer has no test that it conserves light.
- Aircraft: engines, propellers, cockpits and windows are of the right kind and roughly the right size, not copies. Control surfaces are drawn as lines and do not move. The wing area used is the published one; the extra chord near the body of the larger jets is drawn outside it.
- Vehicles: their shapes between published dimensions follow a few public photographs by eye, and are simpler than the real ones. Edges are sharp but for a weld. Crew are left out, because the people do not yet stand being seen so close.
- Helicopters: windscreens are the right place and not the right shape; engine intakes are plain discs; the crew of the Black Hawk and Chinook are hidden by dark glass.
- Only the F-35A and F/A-18F have been through the flight model.
- The F-35A is drawn by eye between published dimensions. She has no undercarriage, lights or control movement, her panel lines are few and only indicative, and her pilot is a helmet and shoulders.
- `MAX_FRAME_LINES` is repeated in `programs/sheets.cap` because Shroud's text cannot be used without its layout.

What comes next, and how far there is to go, is in [PROGRAMME.md](PROGRAMME.md).
