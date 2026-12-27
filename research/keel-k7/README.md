# Keel K7: persistent graphics host, native mesh compiler and the Windward game

**Status:** experimental prototype. `GPU-CAPABILITY.md` proposes how the C host could give way to Capstan. It is not part of Keel, not a supported contract and not an approved GPU backend.
**Built and tested on:** `66ea208b1842d34ada984b721cdc37adf54892f7`.

Capstan code generates two ships, Hobsons Bay and Melbourne as indexed meshes, and holds the rules of a small sailing game. A C renderer draws them on Linux and, compiled to WebAssembly, in a browser.

This is a demonstration of Capstan only. It is not affiliated with *Enterprize*, *Alma Doepel* or the organisations that run them. It is not for navigation.

**Keel has an [Acceptable Use Policy](ACCEPTABLE-USE.md), and by downloading or using it you agree to it.** Everybody it draws is a clothed adult, and it must stay so.

**Building the human medical component?** Start with [FOR-THE-MEDICAL-WORK.md](FOR-THE-MEDICAL-WORK.md).

## Conflict with the Capstan-only policy

`docs/keel/FROM-SCRATCH-AND-CAPSTAN-ONLY.md` allows no C, JavaScript or other non-Capstan code in a shipped Keel subsystem. This prototype has all of these, so it needs the maintainer's decision under section 9 of that policy. The proposed exception:

| Section 9 asks for | Proposal |
|---|---|
| Functionality and boundary | Drawing only, in this folder: `host/` (C), `shaders/` (GLSL), `web/` (HTML, JavaScript and C). Geometry, scene content and game rules stay in Capstan. |
| Why not Capstan now | Capstan has no OpenGL or WebGL interface and no WebAssembly target. |
| Security and supply chain | The C code, graphics driver and shaders are trusted. EGL and OpenGL ES come from the system; Emscripten builds the browser version. No engine or library source is copied in. |
| Licence | No licence question is open. The shoreline comes from locality boundaries under CC BY 4.0, credited in `NOTICE`. |
| Minimum authority | A client holds one socket with fixed rights and a byte budget. The Linux host runs under a system-call allow list. |
| Removal | Move pack validation and handle bookkeeping to Capstan first, then command construction once Capstan has a platform graphics interface. No date is set. |
| Approval | Not given. |

By size, the source is 810 KB of Capstan (which includes the shoreline table), 89 KB of C including tests, 107 KB of shaders and 49 KB of web pages.

## The voyage: Yanonung Quay to Gem Pier, and round to Workshops Pier

`web/gempier.html` shows *Enterprize* springing off the quay in Docklands, going down the Yarra under engine and sail, and berthing at Williamstown under engine with her sails stowed. `capstan/voyage.cap` holds the seamanship and works out every crew joint; `capstan/stage.cap` composes each frame, cameras included.

- **Lines, sail and fenders:** headline, forward spring, aft spring and stern line, topsail first out and last in. Six fenders live below in the forecastle. One hand goes down through its port door and passes them up; others swing each one level and put it out foot first, over the rail and between two of the port shrouds, three to each mast, and let it down by its lanyard. The two boards live on deck just behind the shrouds, and are too long to go between them: one hand puts a board out before the foremost shroud and passes it aft, outside them all, to another, and both clip it on (`capstan/fenders.cap`). One loose fender is kept at the stern: its line lifts it only as far as the rail, and there it is bent in over it. A gaff goes up level until its throat is home, and then its peak. These follow David's description.
- **Mooring:** every line has somebody's hands on it whenever it is off its posts, and everybody handles lines. One hand at the rail throws it and tends it, one at the post pays it out, takes it in and makes it fast, and one ashore catches the eye, walks it to the bollard and drops it over. The forward spring goes first, while she is still seven metres off the pier. That is too far to throw a mooring line, so a heaving line is thrown and the mooring line hauled across by it. The other three are near enough to throw (`capstan/mooring.cap`). The heaving lines are kept in the bosun's locker, a bench on the starboard side of the forward deckhouse, whose lid opens. She has four open eyes a side, two at the bow, one abaft the fore shrouds and one near the stern: the headline and the forward spring go out through the foremost, the aft spring through the one near the stern, and the stern line over the cap rail. Each is led back aboard round the outside of everything and lies coiled, ready to throw. No line goes through a pier. Where each hand is follows from how much line is out, so the line moves only as hands move it (`lib/people/linework.cap`). That lines are always handled, by everybody, and when a heaving line is used follow David's description; who has which line, the times and how far a line can be thrown (four metres) are made up.
- **Going aloft:** two of the crew fetch climbing harnesses from the forecastle first, then go up the fore ratlines, one each side, clipped to a line that runs up beside the shrouds. At the masthead they change over to a strop, and on the yard to its jackstay, one lanyard at a time so that one is always fast (`capstan/climbing.cap`). The gear, the line, one up each side and the clipping at the top of the mast follow David's description; how it is rigged and what it looks like are made up, and it is not a guide to working aloft.
- **Made fast on her posts** (`capstan/turns.cap`, `research/keel-sailing/lib/bitts.cap`): one hand leads the line round the post while the other takes it a little further on, for three round turns and a locking turn led down across them, and takes them off the same way. The second line on a post goes on above the first and comes off before it. A line got ready to throw is hauled in over the rail hand over hand and coils down as it comes (`capstan/ready.cap`). How many turns, and how fast, are guesses.
- **Halyards** (`capstan/falls.cap`, `research/keel-sailing/lib/belaying.cap`): whoever hauls takes the coil off the pin, pulls off the locking turn, unwinds the three figures of eight, hauls, puts the turns back on and coils the rest over the pin, as David describes. Each rope runs unbroken from its coil by way of its block to what it lifts.
- **A tune:** once the reef is in, the hand who tails the lines aft fetches a concertina from the forecastle, sits on the rim of the grated hatch with it on their left knee, and plays *The Drunken Sailor* nine times through, foot tapping; whoever is near enough cheers up. That somebody plays it on this passage is David's wish; who, where and when are made up. The bellows and the fingers move as the hands library's simulated players moved them (`lib/music/shanty.cap`), and the sound, which the page plays from the first touch on, is worked out reed by reed by the same library (`tools/shanty.sh`), out of doors with one echo off the deck. The fingers curl together and do not each find their own button yet.
- **Weather:** she makes the same passage on a fair day, ahead of a cold front, in steady rain, through squalls, or on the morning of 6 November 2018, Melbourne Cup day, when a thunderstorm came over (`lib/weather/weather.cap`; the page's menu, or `DAY=0` to `4` for the native tools). The first four are made up, of the usual kinds on Port Phillip. The last has its wind and sight from Melbourne Airport's reports (YMML, by the [Iowa Environmental Mesonet](https://mesonet.agron.iastate.edu/request/download.phtml?network=AU__ASOS)), some 20 km inland; its rate of rain is chosen to fit the reports' words, and where they give no gust it is worked out. Rain falls and rings the water, decks and canvas are wet, the cloud is down, distance goes grey, and the seas shorten and break white as the wind rises.
- **Shortening sail:** the wind decides, not the clock (`capstan/heavy.cap`, `lib/sails/shorten.cap`). Each set of sail has a gust that would lean her 15 degrees, worked out from her own hull and sail areas, with wind and gust related as in the [MCA's guidance for sailing vessels](https://assets.publishing.service.gov.uk/government/uploads/system/uploads/attachment_data/file/295019/sib_sailing_13_may_10.pdf). Her crew begin to take in the next sail two minutes before the gusts reach nine tenths of it, for a squall can be seen coming: topsail and main topmast staysail first, then a reef in the mainsail, then the mainsail and jib, and last the foresail and staysail. Assumed, for nobody has published them: her weight at the waterline, the 15 degrees, and the two minutes. The hands haul down, go aloft clipped on to stow, and tie the reef in along the boom.
- **Gybing:** when the wind comes across her stern with time left to sail, she gybes: only Cup morning asks it of her. The mainsail goes over first, with a hand on its sheet at each quarter, then the foresail and the headsails, and the yards are squared (`set_on`, `braced` in `capstan/hoist.cap`). A sail on the other side is the same sail seen in a glass, so no second set is kept. The order is ordinary practice; the times are ours. On the other days the wind crosses only minutes before the sails come in, and she keeps them where they are. Her flags stream with the wind felt aboard.
- **Engine additions:** figures with 18 joints, lines that stretch and sag between ship and shore, objects fixed to the ship, a second and wider shadow map, sheltered-water waves, and new façade, timber, concrete, steel, cloth, skin and plumage shading.
- **Depths:** declared depths from Ports Victoria Notice to Mariners 329(T) of 2026. No figure is shown where the notice gives none. The Williamstown Channel is declared at 15.5 m; the water off the heritage pier (Workshops Pier) and at Gem Pier is shallower, and no depth is published for the water between the Yarra's mouth and Gem Pier that lies outside the channel, so she does not cut across it.
- **Beacons:** those flagged 1 in `capstan/channel.cap` stand at published positions. The rest have published numbers and sides; they are set 12 m outside the channel, by Ports Victoria's rule that beacons here stand 10 to 15 m outside it, but how far along it is by eye. They are drawn hollow on the chart. Beacon 23 is from a 2015 Admiralty light-list amendment, beacon 24 from Victorian Notice to Mariners 181 of 2024, and the Point Gellibrand South Cardinal from notice 623(T) of 2025. Not for navigation.
- **Shoreline:** corrected from Victorian locality boundaries (Geoscape Australia, CC BY 4.0, simplified copy). Victoria Harbour and the river beside it follow the State's 2020 coastline and Vicmap (CC BY 4.0), without Central Pier, which is gone. The rest of the river from Bolte Bridge to Newport, the docks, the training walls and Port Melbourne beach were read by eye off aerial pictures, to about 5 m (see The river's shore). Harbour Esplanade has its tramway on the surveyed line; its trees, traffic and trams, among them an old green one of the City Circle, are by eye. Gem Pier, HMAS Castlemaine, Docklands Stadium and Bolte Bridge use published main dimensions; the other buildings are generic.
- **South Wharf:** *Alma Doepel* lies just below Bolte Bridge, with her gear in eight containers under it. That there are eight, and where, is as reported (Daily Cargo News, 12 March 2026; Tall Ships Victoria gives the berth as 24 South Wharf, the News as 34; the first is used). Their colours, sizes and order are made up, and so are the workshop, hut and fence. `tests/moored.c` checks that nothing under way comes near her.
- **Along the way:** Bolte Bridge has its red girders and traffic; the Shipping Control Tower of 1966 (40 m, from its Victorian Heritage Register entry), Goods Shed 21, a building site on Collins Wharf, the power line and long shed on the north bank, and Spotswood's old pumping station stand about where they do. Nelson Place is a street of terraces in the style of the 1880s and an old Customs House. All of these follow the look of the places in public photographs, which were looked at and not copied; proportions are by eye, and no sign or name is shown.
- **Docklands Stadium and Southern Cross:** the stadium lies along Harbour Esplanade on a concourse a storey up, with steps down to the street, as David describes; its roof is about 41 m above the street (published: 38 m above the playing surface). A footbridge runs from its southern square to Southern Cross Station, whose roof covers a block and is 23 m at its highest, as published. How high the concourse is, and the number of mounds in the roof, are by eye.
- **Not included:** the *Cow Up a Tree* sculpture, because it is an artist's work. An invented sculpture stands on the esplanade.
- **Container ship:** an invented ship of 262 m leaves Swanson Dock with a tug, passes *Enterprize* below the West Gate Bridge and goes out by the channel (`capstan/traffic.cap`, `capstan/boxship.cap`). `tests/clearance.c` checks that she stays inside the modelled channel and clear of banks, beacons and *Enterprize*, and `tests/river.c` that everything under way keeps clear of the banks, the training walls and the ships alongside. No real ship, line or livery is shown.
- **Berth at Gem Pier:** down the Williamstown Channel until she is off the heritage pier, then round and in past the yacht club to Gem Pier: one U-turn to starboard with the tiller hard to port, then bow out, port side to, as David describes.
- **Mooring lines:** each goes over the pier's kerb to its bollard and never through it. What is inside her rails moves with her as she rolls, and what is ashore stays still.
- **Cameras** are in `capstan/cameras.cap`. None is ever inside a building, a ship or a pier, and `tests/clean_ticks.c` draws the same moment twice from every one of them.
- **Shifting to Workshops Pier:** two minutes after she is fast at Gem Pier she lets go, the northerly takes her off, and she goes out round the yacht club, down between Ann Street Pier and Workshops Pier, and makes the same U-turn to lie on the pier's eastern side, bow to Melbourne, as David asked. Parks Victoria says the heritage fleet, *Enterprize* among it, is to berth at this pier. The track, her place along the pier and the timing are made up. The long shed behind the pier has SEAWORKS painted on the gable that faces the water: that a sign is there is David's account, its letters and place are a guess, for no open picture of it was found.
- **Fenders:** white with a blue stripe near each end, three behind each board, as David describes. How they are carried, who does what and how long it takes are made up.
- **Crew:** invented figures. No real person is depicted. What they feel follows the voyage: sun, sail, spray, work, dolphins at the bow, the container ship close by, and the berth made (`voyage_feel` in `capstan/voyage.cap`). Their faces show it, and their shoulders a little.

## Libraries

`lib/` holds what can be used again; `capstan/` holds the ships, places and scenes made with it. `sources.py` lists the files of each program.

| Library | What it has |
|---|---|
| `materials` | 30 named materials (`TIMBER`, `BRAIDED`, `BRASS` and so on) with their finish: roughness, shine, light let through, and detail such as growth rings per metre. `tools/materials.sh` writes the table for the shaders and requires the same text from both compiler back ends. The pixel-by-pixel painting is still GLSL |
| `core` | Meshes, bevelled boxes and beams, sawn end grain, lines laid along a path in one piece (`line_along`, three-strand or braided), repeatable noise, carved letters (`Sign`) |
| `people` | `Person`: a build, a face, hair, clothes and feelings. `random_person()` takes no arguments and makes somebody new, seeded through Seachest because Capstan has no `rand()`; `person_from(n)` always makes the same one. `anatomy`: bones and muscles as one smooth body, which clothes are draped over. `bare`: where the skin is, for any build, for clothes to be laid on. `build`: height, leg and arm length, shoulders, hips, fat, muscle, chest, frame, neck and age, in ranges held to a public survey of 6,068 people. `feeling`: spirits and energy that follow the surroundings over a minute or so, moods that follow the spirits, and passing reactions; `expression`: the muscles of the face. `face`, `hair` (cut, combed, curled, greyed, thinned, and beards), `figure`, and `motion`, which stands, walks and works each person on their own skeleton |
| `land` | `stones`: armour stone, each its own shape |
| `ships` | `first_rate` and `first_rate_ends`: a three-decker from a table of breadths, with her bands of paint, ports and guns, decks, hammocks, stern, galleries, head and a full square rig. `hull` (the form), `planking` (separate strakes with staggered butts, transom and deck planks), `rigging`, `fittings`, `bell`; `yacht`: keelboats from one line each (see Yachts) |
| `sails` | Gaff, square and head sails, stowed canvas, reef points, and a reef gathered in the sail's own foot and tied round the canvas, clear of the boom |
| `buildings`, `plants`, `wildlife` | Towers, apartment towers of five kinds, corrugated sheds, wharves with piles, waling, tyres and ladders, and piers; `works`: containers, lorries, fences, silos, tower cranes, pylons, a building going up; `heritage`: terrace shops, hotels with iron verandahs, a public building in render, the pumping station and the control tower; gums and Norfolk pines; dolphins and an albatross |
| `physics` | `Rope`, `Hawser`, `Raft`, `Fender`, `Warp`, buoyancy from the hull form, and `Berthing` |
| `water` | `spray`: water thrown up from the waterline of whatever hull it is given. The sea surface itself is still in the shaders and the C host; it now finds the depth below it, shows the bottom in the shallows, and laps at rocks, piles and hulls |
| `sound` | `synth`: noise, filters, decaying tones and creaking timber, in whole numbers |

## Drawing from Capstan alone

`capstan/gpu_voyage.cap` draws a whole frame of the voyage through the graphics driver with no C or shader source of ours: the ship and her crew under sail, the West Gate Bridge with its traffic and flags, the banks, the city, sky, sea, wake and reflections. It takes the same frame that `capstan/stage.cap` gives every other build.

- `lib/gpu/device.cap` speaks to `virglrenderer`, an existing service, over a local socket.
- `lib/gpu/shade.cap` builds shaders from Capstan calls. `lib/materials/paint.cap`, `lib/materials/paint_land.cap` and `lib/gpu/air_and_sea.cap` use it, and each material gets a small shader of its own.
- `lib/people/skin.cap` turns a person's joints into the matrices that bend them on the card.
- `capstan/gpu_frame.cap` has the passes: two shadow maps, the mirrored view, depth, then the picture with four samples a pixel.

It is a trial. Its program is built through C, for with the native compiler's runtime it is over the compiler's limit; run it in a directory whose `build/people` holds the crew's tables, or they are drawn by `people/figure`. It borrows `host_display()` to open the socket; [GPU-CAPABILITY.md](GPU-CAPABILITY.md) proposes a permission of its own, which needs a decision before anything ships. It has been run only on a software driver on Linux. It leaves out Williamstown's front, the street behind it and the boats at the river's wharves, which would take the program over the compiler's limit.

Still behind the C renderer: clouds are a flat layer, not volumes; the sea is flat with painted waves, so nothing rises and falls on it; hair does not move in the wind; containers, ship's steel, the bell's brass and the fine wear on boots and faces are plainer; and there is no glow round bright things.

## The film and its sound

`capstan/film.cap` is one list of shots. `tests/film.c` draws them through the renderer and pipes the frames to ffmpeg; `capstan/soundtrack.cap` makes the sound for the same shots and writes a WAV file. Both step the same voyage, so the splash that is heard is the splash that is seen. All of the sound is synthesised: there are no recordings in it. The wording and lettering on the ship's bell are assumed. The Australian and Aboriginal flags fly on the West Gate Bridge; which stands on which tower is assumed.

- **Berthing:** from the moment the forward spring is fast at Gem Pier, *Enterprize* is moved by engine, line, fender and water forces, not by a path. The engine order is timed; the hands on the lines follow a simple rule.
- **Hair:** each lock bends in the apparent wind by its length and stiffness. This is a quasi-static formula in the vertex shader, not a strand simulation.
- **Reefing:** the crew tie in one reef and shake it out again on the way down. The wind does not freshen to call for it; it is there to show the work.

## HMS Victory

![HMS Victory under the West Gate Bridge with her topgallant masts sent down](images/victory-west-gate.jpg)

`capstan/victory*.cap`, `capstan/passage.cap` and `capstan/broadside.cap` add HMS *Victory*, 104 guns, about as she was in 1805. She sails *Enterprize*'s own track from Victoria Harbour to Williamstown, with *Enterprize* ahead of her, and then fires a broadside out in Port Phillip. *Enterprize*'s voyage is read and not changed.

**A demonstration only.** It is not affiliated with the ship, her museum or the Royal Navy, and is not for navigation.

- **Published:** length of the gun deck, breadth, draught, length over all, height of the main truck, and her guns by deck. `tests/test_victory.py` holds the model to them.
- **From photographs, by eye:** hull lines, spar lengths, deck fittings, colours, and the carved work at her two ends (`capstan/victory_carving.cap`): the royal arms between two cherubs, the head rails, the stern's three rows of lights between balustrades, its figures, trophies, name and lanterns, checked against photographs of her at Portsmouth. No photograph is included and nothing is a scan. The royal arms are simplified. Her sides are a little darker than the pale ochre (NCS S 3020-Y40R) she has worn since 2015. Her people are the K7 crew in their own clothes, not seamen of 1805, and sixteen stand for some 850.
- **Patina:** a material of its own, `WEATHERED`. Paint chalks and wears at the plank edges; rust runs from her chain plates and port hinges, and grime from the sills; there is soot round the ports, salt above the water and weed at it; and the copper has gone green where the water does not scour it.

### What does not fit

She has no engine. Wind on the canvas she has set, less the drag of the water, is all that moves her.

| Place | The trouble | What is done |
|---|---|---|
| Yanonung Quay | She cannot turn in the berth | She starts from a mooring off it, and casts |
| Bolte Bridge | About 25 m clear; the head of her lower mainmast alone is 30 m up | **The bridge is left out of her voyage** (`docksopen`), and so is what drives over it (`streetopen`) |
| West Gate Bridge | 50.1 m clear at high water, and she stands 62.5 m | She sends down her topgallant masts, goes under at 46.6 m, and sends them up again |
| Gem Pier | *Enterprize*'s U-turn there is 34 m across | She anchors in the Williamstown Channel, some 800 m off |

No depth is published for Victoria Harbour, so nothing is claimed about whether she would float there. Below it she has 1.3 m or more under her keel at Chart Datum. The wind is *Enterprize*'s light northerly freshened to 12 knots.

### The broadside

![Her port broadside, going off from forward aft](images/victory-broadside.jpg)

Fifty-two guns go off by thirds from forward aft in a little under two seconds. The iron comes to 1,148 lb, as published. Speed of shot, weight of powder and her stability are assumed.

- **Recoil:** each gun runs in by its own momentum until its trucks and tackles stop it.
- **Roll:** all of it together rolls her 0.84 of a degree. Films show more.
- **Shot:** laid just above the level, a 32-pounder's strikes the sea some 500 to 560 m off, skips and strikes again.
- **Flame, smoke and spouts:** a tongue of flame for about a tenth of a second, then a jet that rolls up, thins and drifts (`shaders/smoke.*`). It is thinner than black powder really made, so that the ship can be seen. It throws no shadow and does not show in the water.
- **Sound:** see below.

### Redoutable, and sinking her

![Redoutable going down by the bow, abandoned](images/redoutable-foundering.jpg)

The French *Redoutable*, 74 guns, fought *Victory* at Trafalgar and foundered the next day. Here *Victory* fires six broadsides into her at ninety metres in Bass Strait (Port Phillip is too shallow to cover her). Her colours come down, everybody leaves her in longboats or swimming, and hours later she sinks. Nobody is shown hurt.

**How she sinks is worked out, not scripted:**

- **Shot against oak** (`lib/physics/oak.cap`): the resistance law of Robins, Euler and Poncelet, fitted to two published trials of a 32-pounder.
- **Hits** (`capstan/engagement.cap`): each of 312 shots is followed from its gun, with scatter, to her side. Those that touch the sea first skip and strike low.
- **Flooding** (`lib/physics/founder.cap`): her hull is cut into some two thousand blocks from the lines she is drawn with. Water passes each hole and port by the depth of it, and collects in her hold and on each of two gun decks, at its own level in each. It goes from one to the next only by the hatchways, and changes how she floats, leans and trims.

251 shots strike and 227 come through, but only 12 at the waterline. She settles for eight hours and goes in under a minute.

**What takes her in the end is water on a deck.** The same 450 tonnes lets her stand up again if it is in her hold, and lays her over 31 degrees if it is on her gun deck. The light wind on her topsails decides which side her ports go under. She falls 36 degrees that way, goes down by the head, and her stern comes up out of the sea.

**The time is not a finding.** Change one assumption at a time and it moves a great deal:

| Changed | She lasts | And goes |
|---|---|---|
| As drawn | 8 h 15 min | 36 degrees over |
| Holes close to 60% of the ball's size, not 45% | 5 h 55 min | the same way |
| Holes close to 30% | she is still afloat after twelve hours | |
| Guns laid half a metre lower, or higher | 3 h 53 min, 10 h 38 min | the same way |
| The same shots scattered by other dice | 6 h 1 min | the same way |
| No wind | 5 h 10 min | upright, by the head |
| Twice the wind | still afloat: it leans the holes clear of the water | |
| Half the swell and half the roll | still afloat | |

- **Published:** her length, breadth, draught, displacement and guns. Sources differ on breadth and draught by up to half a metre. Her underwater lines were filled out by eye until they displaced what is published, within 3%.
- **By eye or assumed:** her other lines, colours and carving; masts, sails and deck fittings, which are *Victory*'s made to her size; the thickness of her side; scatter; stability; how much of her can fill; her hatchways; the wind; and that her guns break loose at 28 degrees.
- **Left out:** damage to masts and rigging by shot, pumps, plugs, bulkheads, trapped air as a thing that holds her up, ballast and shot that shift, fire, and her own reply. *Victory* is drawn with rather too much ship under water: her lines would displace about 4,380 t, not some 3,560. That does not touch this sum, which uses the published figure for her roll.

![Ten oars and twenty-five people, with swimmers beyond](images/redoutable-boats.jpg)

- **The boats:** five boats and thirty swimmers stand for a crew of over six hundred.

### The last of her

![She lies over and goes, her fore topmast broken off](images/redoutable-topmasts.jpg)

Sixty-six seconds, drawn at twenty-four frames to the second (`capstan/foundering.cap`). Nobody is aboard.

- **Topmasts** (`lib/physics/spars.cap`): two things bend a topmast at the cap below it. One is its own weight, with its yards and sail, as she leans. The other is the sea, once the sail is dragged through it. **When that is more than pine of its thickness bears, it breaks.** The fore goes first, with its sail under water. The mizzen follows, its break eight metres clear of the sea, and the main a quarter of a second after it. Each then hangs by its rigging, and falls and floats as its weight and the water take it.
- **Sails** (`lib/physics/canvas.cap`): each topsail is a net of threads that do not stretch, pushed by wind and then by water. When its mast goes, its sheets part.
- **What is loose** (`lib/physics/afloat.cap`): 182 casks, spars, gratings, hammocks, chests and boards. They slide when her deck is too steep, float off as the sea reaches them, are drawn down with her, and come up.
- **Water and air:** each port is seen to fill as the sea reaches it, and air is blown out of her hatchways and stern.
- **By eye or assumed:** the strength of the pine, and that rigging takes 60% of the bending; how the thrown water looks; what was on her decks; that no seam of a sail gives. **Not modelled:** ropes going slack, yards coming away, her lower masts, her hull straining or breaking, and anything below the surface.

### Shattered wood

![A broadside striking, eight times slower than life](images/redoutable-struck.jpg)

- **Holes** (`lib/ships/breach.cap`): her planking is cut, not painted over. Each hole is long and ragged along the grain, with the ends of the planks, the timbers behind and the ball's own path to be seen in it.
- **Splinters** (`lib/physics/splinters.cap`): only the wood missing from a hole is thrown. Each large piece is a stiff body with its own size, weight and spin; it falls, strikes the sea, floats and lies flat. Some 400 are followed at once. Smaller chips fall by a simpler rule in the shader.
- **Planks** (`lib/physics/planks.cap`): where the pegs shear, a plank is a beam loose for a metre or so. It is driven in, springs back, quivers at the pitch of such a beam, and stays sprung.
- **Assumed:** how much of the wood goes outward, how fast, how much of the blow a plank takes, and how far it stays out. Splinters inboard, which did the harm, are not shown.

### The longboats

`lib/physics/rowing.cap` works out each oar through the stroke, and the boat's speed from the push of the blades against the drag of the hull: 3.3 knots at about 100 watts a man, with a small surge at every stroke. There is a model for every frame of the stroke, so nothing jumps.

### If her powder had gone up

![Her magazine exploding, with Victory standing off](images/redoutable-magazine.jpg)

**This is a what-if, not what is said to have happened to her.** Everybody is off, and *Victory* stands 480 m away. `lib/physics/magazine.cap` starts from 21,500 kg of powder, a French seventy-four's regulation allowance, taken to be worth 40% of its weight in TNT.

- The fireball comes out 94 m across and lasts about seven seconds (Baker's fit). The push of air follows Kinney and Graham, reaches *Victory* in 1.4 s and heels her two degrees.
- Her main and mizzen masts go up whole. The fore half rears up as its broken end fills, and is gone in some 40 seconds.
- **By eye or assumed:** where she breaks, how fast the pieces and masts are thrown, how open the broken ends are, and the look of the fire. All the powder is taken to go at once.

### The sound

`capstan/victory_score.cap` writes a score: what is heard, when, how loud and from where. Everything is heard as late as its distance makes it. `tools/mix.py` plays it from 24 recordings, listed with their makers and licences in [`sound/`](sound/README.md). The guns, and the open air's answer to them, are built on a real cannon at Fort McHenry; `tools/compare_sound.py` measures them against it. There are few sounds, with only a quiet sea under them.

- **Only the guns have a real one to answer to.** From 250 Hz to 4 kHz they keep within about 5 dB of it, and mostly 3. Below 100 Hz they are deeper on purpose: its microphone lost what a big gun has most of.
- **The rest is made from other things.** Breaking oak is slammed windows and a creaking dock. A mast is all of those.
- **It has been judged by its picture and its levels, and not by ear.** The first two versions were made without recordings, and were bad.

### Her wake, worked out

A ship's waves are far too slow to hear. What is heard of a wake is the air in it. `capstan/victory_wake.cap` takes her speed, the seas she meets and where the film is seen from, and prints the pressure at the ear, 48,000 times a second.

- **Air** (`lib/physics/wash.cap`): the sea heaps up at her bow by her speed squared over 2g, falls over as a sheet, and takes air down. At 2.8 m/s that is 17 litres a second on each side. Below 1 m/s it takes none, and she is silent.
- **Bubbles** (`lib/physics/bubbles.cap`): each rings at the note its radius gives (Minnaert) and dies as it loses heat and sound. How many there are of each size follows Deane and Stokes's measurements of breaking waves. There are about 490,000 a second at that speed on each side.
- **Against real water:** in the takes where she has most way on, its share in each octave from 125 Hz to 15 kHz is within about 3 dB of a recorded beach (`4-182613-A`). Nothing was tuned to that. No recording of a ship's bow wave has been compared.
- **Assumed:** how thick and how long the sheet is, how much air it takes, how far a new bubble is squeezed, the shares of her sides and stern, and the seas. They set how loud she is and how large her largest bubbles are.
- **Left out:** clouds of bubbles ringing together, the slap of water on her side, spray, and her hull standing in the way of the sound. It is used only for her passage.

### The sea's answer

What falls into the sea moves it (`lib/physics/swell.cap`).

- **A hollow:** each eighth of a mast, each length of her side and each great beam digs one, with a rim as high as it is deep. How deep comes from its weight and speed: the deepest that her topmasts dig, under a topsail yard, is 0.9 m.
- **Rings:** the hollow fills, heaps up and goes out as waves, the long ones ahead, by Cauchy and Poisson's solution for deep water. The sea is the sum of them all: 57 in *Redoutable*'s last minute. `tests/test_swell.py` works the solution out again by itself and agrees to one part in a hundred.
- **What they do:** the picture's sea is raised by them and is white where it broke, and the casks and chests ride them. A mast that slaps down throws up a sheet of water along its length, and each length is heard as it strikes.
- **The renderer** takes the heights as a map (`k7_dev_swell`), 192 by 192 over 124 m, or 186 m for the magazine. The browser build does not send one, so there the sea is as it was.
- **Assumed:** a quarter of what a body brings goes into the hollow, none is deeper than half its breadth, and the masts the magazine throws up weigh 19 t each.
- **Left out:** *Victory* does not rock to the rings, which are far shorter than she is. The magazine's own blast does not press on the sea, and its floating beams do not ride the waves. The two halves of the hull make none as they sink.

### Her gunports, to orders

`lib/physics/portlid.cap` opens and shuts the ports of the three gun decks, each deck and side by itself. `capstan/gunports.cap` takes the orders from the keyboard: `close all`, `open lower`, `close starboard`, `open port upper`.

```sh
S=$(python3 research/keel-k7/sources.py gunports)
build/capstanc build --strict --release --root . -o /tmp/gunports.c $S && cc -O2 -std=gnu11 -w -Iruntime /tmp/gunports.c -o /tmp/gunports && /tmp/gunports
```

- **To shut,** a deck runs its guns in and then lets go its lids. A lower-deck lid weighs 97 kg and strikes its frame at 4 m/s after 0.6 s; nothing holding it, it would strike at 5.6.
- **To open,** each lid is hauled up by its tackle in about a second, and the guns run out when the last is up. No lid moves while a gun is out through it.
- **An order given halfway** waits until the crews have finished what they are at.
- **Assumed:** the pull on the tackle (1,250 N, five or six men), its drag as it runs out, how much a lid bounces, the 2.9 s to run a gun in or out, and how the crews differ. The ship's roll is left out of the lids' swing.
- **Shut,** her lids show their black outsides on the ochre bands. Open, she is as she was before, but for hinge straps and a slightly different lie of the lid.

### The rest, worked out

`capstan/victory_waves.cap` makes a sound of its own for each of some 1,000 things in the film, from the engine's own numbers. `tools/mix.py` places them, and falls back on the recordings if it is not given them.

- **Guns** (`lib/physics/blast.cap`): the push of air from each charge, as long as Kinney and Graham's formula says and in Friedlander's shape, then the gas roaring out of the muzzle, and both again off the water. What comes back after it is worked out too (below).
- **Oak and masts** (`lib/physics/ringing.cap`): each splinter rings as a bar of its own length and thickness, set going by a run of cracks, a few great and many small. An oar on its thole is the same.
- **Groans, lids and gun trucks** (`lib/physics/ringing.cap`): timbers under strain hold and slip many times a second, and the harder she is strained the higher they groan; a lid strikes with its weight and speed; a truck knocks at every seam of the deck.
- **Air driven out of her** (`lib/physics/plunge.cap`): a wind's own eddies at the edges of a hatch, with spray in it. It is higher and more like spray than the recorded wind it was compared with.
- **Splashes, oars, the sea going past or coming in, and what comes up** (`lib/physics/plunge.cap`): the air each shuts in, by its weight and speed, as bubbles.
- **Clouds of bubbles** (the same file): a cloud also swells and shrinks as one body, at a note set by its depth and by how slowly sound goes through water a tenth full of air (Wood's equation, about 40 m/s). A cloud 0.4 m deep rings at 25 Hz and at three, five and seven times that. How strong this is was chosen, until the share below 250 Hz was near that of recorded beaches and stones. The tenth is assumed.
- **The magazine** (`lib/physics/blast.cap`): its push, then sixteen kegs lit late, each scaled by the cube root of its powder, then the fire, whose eddies darken as the ball grows. The number of kegs, the fire's strength and how fast it fades are assumed. Up to 2 kHz it is within about 5 dB, octave by octave, of the roar made earlier from recordings; above that it is brighter. No recording of a magazine exists to compare it with.
- **What is heard at once** (`tools/mix.py`): at most four of the water's sounds at a time, two of a kind, the loudest first; they are held down while a blow lasts; and a sound from a stretch of sea reaches the two ears differently.
- **Against the real thing:** the three guns measured fall 20 dB in 0.34 to 0.44 s, and the Fort McHenry gun in 0.44. From 500 Hz to 8 kHz most guns are duller than that recording, by up to 10 dB; it overloaded at the shot, which brightens it. Splashes and pouring water lie among the recorded ones. Oak lies between two recordings of cracking wood.
- **Assumed:** how loud each kind is played against the others, the share of the powder that goes into the blast, the strength of the muzzle's roar, the number of cracks, and how much air a splash takes.
- **What answers a gun** (`lib/physics/answer.cap`, printed for each take by `capstan/victory_air.cap`): water lying flat throws a sound on and not back, so the echo comes off the two ships. Each side and each sail is cut into half-metre patches that throw back what falls on them (Kirchhoff), spread over the time the crack takes to cross them. Canvas lets the low notes through, and the air takes the high ones. A plain wall gives back what a mirror would, within 6 per cent. How far a ship's planking stands in and out (90 mm at most), the weight of the canvas and how her yards are braced are assumed. There is no shadow of one sail on another.
- **The quiet sea** (`lib/physics/open_sea.cap`): small waves breaking here and there, as many as leave as much of the sea white as Monahan and O'Muircheartaigh (1980) found for the wind. It comes to 38 dB in a wind of 4 m/s and 49 dB in 8. How big a breaker is, how long it lasts and how much air it takes down are assumed, and no recording of the open sea has been compared.
- **With both, nothing in the film's sound is a recording** (`mix.py score.txt out.wav wake.txt waves.txt air.txt`). Without them `mix.py` still falls back on the recordings.

### Building it

```sh
python3 research/keel-k7/build_packs.py                # add names to build only some
python3 research/keel-k7/tests/test_victory.py         # her size, passage and broadside, in both back ends
python3 research/keel-k7/tests/test_swell.py           # rings from what falls in, against the solution of 1815, in both back ends
python3 research/keel-k7/tests/test_ports.py           # her gunports, and orders to them, in both back ends
python3 research/keel-k7/tests/test_sounds.py          # guns, oak and splashes against their formulas, in both back ends
python3 research/keel-k7/tests/test_wake.py            # the note of a bubble, and how loud she is by her speed
python3 research/keel-k7/tests/test_founder.py         # shot against oak, flooding, and the engagement, in both back ends
python3 research/keel-k7/tests/test_shattered.py       # oars, splinters, planks and powder, in both back ends
python3 research/keel-k7/tests/test_foundering.py      # decks, topmasts, sails and what floats off, in both back ends
cc -O2 -std=gnu11 -w -Iresearch/keel-k7/web/shim -Iresearch/keel-k7/build -o victory research/keel-k7/tests/victory.c research/keel-k7/host/k7_core.c research/keel-k7/host/k7_admit.c -lEGL -lGLESv2 -lm
cd research/keel-k7 && ../../victory OUTDIR 1280 720   # after test_victory.py; on a machine with no display, EGL_PLATFORM=surfaceless
build/victory-score > score.txt && python3 tools/mix.py score.txt sound.wav   # capstan/victory_score.cap, built like the rest; needs numpy, scipy and ffmpeg
```

### Limits

- Not in the browser pages yet: `web/gempier.html` still shows *Enterprize* alone.
- A sail is either set or furled; nothing between is drawn, and she sends masts up and down between frames. Yards turn, and their braces with them. The ensign does not swing with the wind.
- The container ship and *Lady Cutler* are left out of her voyage.
- The renderer in Capstan alone (`lib/gpu`) has neither `WEATHERED` nor smoke.

## Compared with Last Light

[Last Light](https://github.com/DavidFernee/Capstan/pull/1180) is the original interactive sailing game (`demos/last-light`, in pull request #1180, not yet merged).

![Last Light on the left, Windward on Keel K7 on the right](images/last-light-and-windward.jpg)

| | Last Light | Windward on K7 |
|---|---|---|
| Course | Five lanes, 16 gates in sequence | Free steering on Hobsons Bay, round four marks and home to Williamstown |
| Wind | Set by gate: beam, broad or close reach | Shifts and gusts; you tack and gybe |
| Sail trim | Six sails trimmed separately, six settings each | One sheet setting for all sails, or the crew trims |
| Ship | Sprites drawn from a 3D model at start-up | Full 3D mesh of *Enterprize* every frame, from four views |
| Setting | Painted dusk and lighthouse | Shoreline, city, bridge and beacons built as geometry |
| Sea and light | Animated 2D image | 3D waves, reflections, shadows, haze and light through the sails |
| Same rules in the browser | No, the browser version has its own JavaScript simulation | Yes, the same Capstan source, with identical traces |
| Drawing code | Capstan | C and GPU shaders |

Last Light is ahead on two points: its native version draws everything in Capstan, and it lets you trim each sail.

## Build and check

From the repository root, after `make native`:

```sh
research/keel-k7/tools/materials.sh --check   # the shaders' material table is current
python3 research/keel-k7/build_packs.py       # both compiler back ends; packs must be byte-identical; also the light ones a telephone gets (lib/core/lighten)
research/keel-k7/build_host.sh                # needs libegl-dev and libgles-dev
python3 research/keel-k7/tests/test_k7.py     # boundary, lifetime and rendering tests on the real host process
research/keel-k7/build_web.sh                 # Emscripten; tested with 3.1.6
research/keel-k7/build_game.sh                # game traces, then the browser game
python3 research/keel-k7/tests/test_shrink.py # packs set out for sending come back whole, and damaged ones do no harm (needs NumPy, as building the pages does)
python3 research/keel-k7/tests/test_physics.py # the physics library against theory
python3 research/keel-k7/tests/test_people.py  # bones, strides, and that no two people are alike
python3 research/keel-k7/tests/test_anatomy.py # three hundred bodies measured, beside the survey's figures
research/keel-k7/build_party.sh               # what the next four tests run
python3 research/keel-k7/tests/test_covered.py # no skin comes through anybody's clothes
python3 research/keel-k7/tests/test_reach.py   # no arm does what an arm cannot
python3 research/keel-k7/tests/test_someone.py # people from words and measurements
python3 research/keel-k7/tests/test_grown.py   # everybody is a grown adult, and clothed
python3 research/keel-k7/tests/test_feelings.py # spirits, faces, and the voyage with its memory cleared as a page clears it
python3 research/keel-k7/tests/test_yachts.py  # every kind of yacht, against its published measurements
python3 research/keel-k7/tests/test_pulls.py   # each muscle of the face, seen from in front and from the side
python3 research/keel-k7/tests/test_mooring.py   # every line in somebody's hands, letting go and coming alongside
python3 research/keel-k7/tests/test_aloft.py   # one hand for the ship: two of the crew on the ratlines and the topsail yard
cc -O2 -Iresearch/keel-k7/web/shim -Iresearch/keel-k7/build -o clearance research/keel-k7/tests/clearance.c -lm && ./clearance  # after build_game.sh; tests/river.c, tests/moored.c and tests/ladycutler.c the same way
python3 research/keel-k7/tests/test_people.py  # bones, builds and random_person()
python3 research/keel-k7/tests/test_gpu.py    # drawing from Capstan alone; the picture needs virgl_test_server
python3 research/keel-k7/tests/web_smoke.py   # needs Playwright and Chromium
```

To play, run `cd research/keel-k7/build/web && python3 -m http.server`, then open `/windward.html`. `/index.html` is the scene viewer and GPU benchmark. None of this is connected to CI yet.

## What was checked

| Check | Result on this source |
|---|---|
| Scene packs from the native and C compiler back ends | 88 of 88 byte-identical |
| Game and voyage traces in the native, C and WebAssembly builds | 717 checkpoints identical |
| Weather and shortening sail (`tests/test_weather.py`) | Each kind of day reads as written; every sail is in before the gusts are more than she stands with it set, in each day. The aloft, mooring, clipping and nobody-goes-through-anything tests run in rough days too |
| Sails and spars against her rigging (`tests/test_clips.py`) | None of *Enterprize*'s goes through a shroud, stay or line: three trims, ten ways set, and at every height as each sail goes up and comes down. Cloth that flutters in the shader is not followed |
| *Victory*'s sails and yards against her rigging (`tests/test_victory_clips.py`) | None goes through a shroud, stay or mast, set or taken in, square or braced round by four degrees at a time to 40, which is as far as her lower yards go; nor her jibs, gaff or boom. Her lower yards hang lower and further from the mast than before, a yard that is down is braced no further than the shrouds beside it let it, and her royals are cut higher in the foot over the topgallant stays |
| Hands on deck (`tests/test_aloft.py`) | Nobody moves more than 200 mm in a tenth of a second, and no two come within 300 mm; aloft, a hand and a foot are fast at every moment |
| Every part of her side is there (`tests/test_whole.py`) | Chain plates, preventer plates, channels, deadeyes, wale, freeing slots, open eyes, anchors and close planking, each looked for from alongside in its own colour, on *Enterprize* whole and on both of the plainer copies a telephone has |
| Nobody goes through anything (`tests/test_apart.py`) | Every hand's body against the ship as she is drawn, the fenders and everybody else, all through the voyage, and each fender against the ship on its way out, and the ends of the concertina against its player, the others and the ship: no bone, as thick as the flesh on it at its thinnest, is in anything. A fender gives 45 mm where it goes out, for two shrouds are hardly wider apart than it is. Fingers, clothes and the guests ashore are not followed |
| The eye of a mooring line (`tests/test_throwing.py`) | Real rope: it opens and shuts in the air, goes round its bollard at every one of 9,066 moments, and stretches 6% at most |
| Physics against closed-form answers (`tests/test_physics.py`) | Rope sag within 4%, line sag within 1%, drift within 5%, turning within 10%; native and C builds identical |
| People (`tests/test_people.py`) | 64 made from numbers, all different, 1.51 to 1.94 m; arm bones keep their length within 4 mm in twelve tasks; planted feet slip 3 mm at most; two calls of `random_person()` make two people |
| Bodies (`tests/test_anatomy.py`) | Three hundred measured as a survey measures, heads included: every mean from 4.5% under to 5.5% over ANSUR II's (and NIOSH's for the neck) |
| Joints (`tests/test_reach.py`) | However far they are asked to reach, shoulders and elbows stay inside what a healthy adult's can do |
| Clothes (`tests/test_covered.py`) | No skin in front of the cloth over it, for every guest, on the dance floor |
| Yachts (`tests/test_yachts.py`) | Nine classes within 2% of their published length and beam and 6% of their draught; the Water Police's catamaran within 1% of her length and 3% of her beam; boats of 56 odd lengths and beams all whole; one tack the mirror of the other. |
| The shore (`tests/test_shore.py`) | No sea under ground that stands out of it; the sea beyond unchanged |
| The river (`tests/river.c`) | *Enterprize* passes no nearer than 40 m to a training wall and 22 m to a bank, the container ship 57 m to a wall and 60 m to a ship alongside; the coast does not cross itself. Nobody under way comes within 159 m of the ferry at Nelson Pier |
| The boats out sailing (`tests/regatta.c`) | Through the whole voyage, at least 60 m from *Enterprize*, 77 m from anyone else under way, 36 m from a beacon and 201 m from each other. |
| Pulls (`tests/test_pulls.py`) | Each of the thirteen muscles changes over 100 square millimetres of a face, where it should; lifted or grieving, the middle of the brow moves too; brows leave the mouth alone, and the mouth the brows. |
| Mooring (`tests/test_mooring.py`) | Letting go and coming alongside at three berths: a line off its posts is always in somebody's hands, and never runs faster than 1.9 m/s; a heaving line is used when the gap is too far to throw across, and only then |
| Aloft (`tests/test_aloft.py`) | On the ratlines three of hands and feet are fast at every moment. Against the ropes as drawn, bent by whoever is on them, a hand that holds is within 6 mm of its shroud and a boot within 14 mm of its ratline. No leg is longer than it is, one hand at least is on something between rail and yard, one lanyard at least is clipped on from the deck and back to it, each climber keeps to their own side, and nobody is on the topsail yard while it moves |
| Who may be made (`tests/test_grown.py`) | Nobody under eighteen from 941 ages asked for; the compiler refuses three ways round it; the figure for looking at anatomy is covered |
| People by measurement (`tests/test_someone.py`) | Within 2 cm and 1.5 kg of what was asked for, or refused |
| Capstan-only drawing (`tests/test_gpu.py`) | Shader text identical in the native and C builds; floats right to 1 part in 2 million; bones at rest leave a person unmoved; one frame drawn twice the same to the byte (skipped without `virgl_test_server`) |
| Container ship's clearances (`tests/clearance.c`) | 42 m from *Enterprize*, 34 m from a beacon, 4 m from a bank (her own berth), inside the channel by 6 m at the tightest bend |
| *Alma Doepel* at South Wharf (`tests/moored.c`) | Nothing under way comes within 140 m of her; she floats clear of the wall |
| Work in a frame (`tests/budget.c`) | The heaviest moments of the voyage are drawn, none refused, none plainer than it should look |
| Host tests: rights, budgets, handles, sandbox, injected device loss, repeatable pixels | All pass |
| Pack validator fuzzing with address and undefined-behaviour sanitizers | 3,001,148 inputs, no failure |
| Browser: ten views, benchmark, real context loss and restore | Pass, on a software renderer |

## Speed

On a MacBook Pro (Apple M2) in a browser at 1920 × 1080 with 4× multisampling, the build of 23 December drew *Enterprize*, *Alma Doepel* and the West Gate Bridge in about 16.6 ms a frame (60 a second) and Hobsons Bay in 18.8 ms (53 a second, 95th percentile 33 ms). People, clothes and *Lady Cutler* have been added since and have not been measured.

**On 24 December the voyage was made lighter.** At 1280 × 720, by what is asked of the graphics:

| View | Triangles a frame before | After |
|---|---|---|
| Alongside Yanonung Quay | 12.6 million | 2.8 million |
| From the deck, under way | 12.8 million | 5.0 million |
| Alongside Gem Pier | 13.3 million | 3.4 million |

- **Tiles:** a part is cut into compact pieces of 9,000 triangles at most, so that what is out of sight is left out (`tiles`, `lib/core/mesh`).
- **Plainer versions:** each tile carries up to three of itself in fewer triangles (`lib/core/lighten`), each saying how far it strays from the first. The host draws the plainest that strays by less than 0.7 of a pixel from where the eye is, by less than one texel for a shadow, or by two pixels in the sea's mirror.
- **The limit on a frame's work** now counts what will be drawn, and not every version of everything. A frame over it is drawn plainer, and refused only if its plainest is still too much. Before this, frames beside *Lady Cutler* were being refused.
- **Shadows and sea:** most places are wholly lit or wholly dark, and now cost 5 shadow samples and not 22. Foam is worked out only where there may be some, the sky is drawn only where it shows, exposure is worked out once, and a page redraws the wide shadow map when the view has moved or on every fourth frame.
- **Download:** the voyage is about 79 MB, from 123 MB, and about 31 MB on a telephone. `tools/shrink.py` sets the numbers out for gzip; `web/unshrink.h` puts them back, and the pack is then admitted like any other. A copy put up with only the light models (`data-models="light"` on its first tag) serves a computer those as well.
- **The wait:** the page opens on a picture of her at the quay, and a finger turns her at once through sixty pictures from all round (`tools/round_pictures.py`, 20 kB each). She takes the picture's place from the same angle when she is let go, or once the better models of her and the quay are in. On a cloud machine with the network held to 20 Mb/s and 60 ms she could be turned after 0.15 s; the files she needs before sailing took 3.5 s.
- **Picture:** six views before and after differ by 0.3 to 2.2 levels in 255 on average. Most of that is which windows are lit.

These are counts, not times. The page's menu has *Timings*, which shows the frames a second on whatever computer it is on. No physical GPU has been timed with this version.

The rest was measured at 1200 × 800 with Mesa's software renderer on two CPU cores.

| | K6 | K7 |
|---|---|---|
| Sent per frame | 356,160 bytes | 636 bytes |
| Shader compilation per frame | 37.9 ms | none after start-up |
| Vertex processing and upload per frame | 65.0 ms | none after start-up |
| Triangles in the ship's pack | 7,056 | 71,924 |
| Whole frame, with readback | 353.9 ms | 855.9 ms |

The film program times each pass with `K7_PROFILE=1`. At 1600 x 900 on the same machine a frame seen from the deck fell from 2.85 s to 1.83 s when the sea stopped being shaded where something hides it, and the shadow maps by a quarter to a third when solid surfaces were given an empty fragment shader. Views across open water gained about a tenth. The pictures match apart from scattered pixels along edges. What is left is mostly shading what can be seen, at four samples a pixel.

K7 takes longer per frame here because it does much more shading. The saving is in work that no longer repeats.

## Design

- **`capstan/`** builds every mesh and camera with checked integers and writes one little-endian pack format, `K7PK` version 1. A mesh whose eleventh word is not nought is the one before it again, plainer, and the word says how far it strays. `windward.cap` holds the game: wind, sail trim, steering, tacking, leeway, the course and the wildlife.
- **`host/k7_admit.c`** checks the whole pack before any graphics call: exact offsets, recomputed bounds, every index, a closed list of materials and zero padding.
- **`host/k7_core.c`** is the renderer, shared by Linux and the browser. Handles are never reused. Budgets are charged before anything is created. Two frames can be in flight; a third gets `BUSY`.
- **`host/k7_service.c`** is the Linux host process. Uploads must be sealed memory files, so the bytes checked are the bytes uploaded.
- **`web/`** has the viewer, the game page and a small shim that stands in for the Capstan runtime. The shim has no garbage collector and covers only what the game needs.

## Limits

1. Nothing here is proved in HOL. The C code, shaders, driver and kernel are outside Capstan's guarantees.
2. The Linux sandbox is x86-64 only. A hardware driver needs `ioctl`, which `require-gpu` mode allows, and that exposes the driver.
3. In the browser, WebAssembly and the browser's own sandbox replace the socket boundary.
4. Budgets count logical bytes, not driver memory. There is no GPU time limit, so a hung driver blocks the host.
5. Device loss was tested by injection on Linux and by real context loss in WebGL.
6. Sails move by formula, not cloth simulation. Waves do not respond to the hull beyond a drawn wake.
7. The physics uses assumed values where none are known, among them the height of the ships' centres of gravity. It is for the demonstration, not for stability or mooring calculations.
8. The people are convincing at deck distance, not close to: hair, eyes and smiles most of all. Plazas and suburbs are still generic, and behind the river's first rows of buildings the sheds are generic.
9. In the game only *Enterprize* can be sailed. The handling is plausible, not measured from the ship.

## Where the scenes come from

- **Ships:** published length, beam and mast height, shaped by eye from David's photographs. *Enterprize*'s stern, colours and companionway also follow one of his photographs and a public video he pointed to; nothing from the video is included. "Melbourne" on her lower name board is read from a blurred photograph. *Enterprize* has a tiller. Her deck follows David's description: forward house with the galley door aft and the fo'c'sle door to port, grated centre hatch, both masts, their rake, gaffs, yards and bowsprit (measured on a photograph taken side on, to about 0.3 m; the booms are kept a little high for headroom, and the hatch's length is a guess), clear deck, the after house behind it with its entrance and instruments facing the helm, a mooring post at each corner, and three pin boards a side, abreast each mast and amidships (six pins to a board is assumed). The mooring lines are black braided synthetic; all her other rope is tarred. *Alma Doepel*'s helm and deck layout still need checking by someone who knows the ships.
- **Shoreline:** Victorian locality boundaries (Geoscape Australia, CC BY 4.0), joined and thinned to about 25 m. `tools/make_coast.py` regenerates it. Rock and sand along the edge are generated.
- **Williamstown foreshore** (`capstan/foreshore.cap`, `capstan/waterside.cap`, `capstan/strand.cap`): Nelson Place and the places of the rotunda, visitor centre and playground are Vicmap's (CC BY 4.0, read on 25 December 2026). The turning circle at the pier with its concrete footpath and forecourt, the landings on either side of it, the white gabled building, the boatyard, yacht club, tennis courts, The Strand with its roundabout, the wharves and yards north and east of the reserve, paths and trees were read off aerial pictures by eye, and the look of the buildings by the pier from photographs; no picture was copied. The water's edge is the surveyed one; where the real shore is a wall and a paved yard it is drawn as one, and elsewhere as a bank of stone. The boats, afloat and ashore, have a pack of their own (`fleet`). Heights and backs are guesses, and no business's sign is shown. The pier's own name is on its shelter.
- **Williamstown:** shoreline, wharves, marinas, dockyard buildings and land lots from Victoria's open data (CC BY 4.0), read on 24 December 2026; `tools/data/williamstown.json`, put in place by `tools/make_williamstown.py`. The houses and shops on the lots are invented.
- **Beacons:** the 11 positions published in the K5 work. See the voyage section for the Williamstown and Yarra channels.
- **City:** 24 named towers with published heights, placed to about a city block. Other buildings, houses and trees are generated.

## Next

1. Run the browser benchmark on named GPUs.
2. Replace the generated shoreline and towers with open survey data.
3. Make *Alma Doepel* sailable.
4. Move pack validation from C to Capstan.

## Hands, ropes and hair

- **Hands that hold** (`lib/people/skin`, `Grasp`). A hand is told which rope, how thick, and which way it runs. The wrist turns to it, the fingers wind round it and the thumb closes over. A hand whose arm did not reach stays open.
- **Ropes that give** (`lib/ships/touch`). A ratline hangs in an arc and is pulled into a V by a boot; it draws its shrouds in, and shivers when the boot has gone. A hand draws a shroud aside; the foot rope sags where somebody stands. The shader bends what is drawn by the same rule, so hands and feet stay on it. How far each gives is worked out from loads and tensions that are judged, not measured aboard. No rope is simulated from moment to moment.
- **The crew as Keel's athletes** (`tools/crew_down.sh`, `lib/people/made`). The eight people aboard are made by Keel's one library of people, `research/keel-athletes` (#1367): their own faces, eyes, skin, builds and grown hair, and the fine hands of `research/keel-hands`, nails and all. That library and the ship are too large for one program, so `people/crew_down.cap` writes each of them down as a table, standing as they do on deck, with finer skin round the eyes and the lips than the rest, and `capstan/crew_pack.cap` draws the packs from those. The mouth opens where the lips meet, on the teeth and tongue of `people/face`. Here each corner is carried back to the pose that this library models everybody in, so that on deck they come out as they were made; their crew shirts are the library's own polo (`research/keel-modern`), cut and hung on each of these bodies and written down as a table too, with the collar turned down and one button undone or two; trousers, lifejackets and harness are cut on the same body. Skin that cloth hides is left out (`keel-modern/lib/beneath`). The fourteen guests at the dance aboard Lady Cutler are made the same way, and their evening clothes (`people/evening`) are cut on those bodies: a jacket's shoulder ends inside the head of its sleeve, and cloth hangs across the hollows of a back. The seamen who row and swim from *Redoutable* are five of the crew over again, made plainer for the distance. `people/figure` still draws anybody without a table, in the tests and for `people/someone`.
- **The square course:** the big sail under her lower yard is set on the fair day, once the wind has come round behind her below the West Gate (`capstan/course.cap`). Two hands square the yards by their braces, sheet the sail home from the deck, and clew it up again before the rest of the sails come in; its sheets lead in through the eye abaft her fore shrouds. Its foot is lifted by the same sum in `shaders/mesh.vert` that lowers the head of any other sail. It touches no stay, shroud or other sail at any height (`tests/test_clips.py`). When it is set and who works it is our guess, and nobody is shown at its gaskets: it is loosed when the topsail is.
- **Jackets for the rain** (`lib/people/jacket_from`). On every day but the fair one the crew wear sailing jackets, which `research/keel-modern/programs/handed.cap` cut and hung on each of these bodies, and whoever wears a lifejacket or a harness wears it over the jacket. The cloth is coated, so rain does not soak in: it stands in beads, which grow, run down where the cloth is steep and take up those in their way; the band on the sleeves sends light back. What a jacket covers altogether is not drawn (`shaders/mesh.vert`), so no shirt or arm comes through it, and in the shadows it is left out as well. The jacket goes with the bones of whoever wears it and does not swing by itself: wind does not yet fill it.
- **The first forty seconds as a film** (`tools/reel.sh`, `web/gempier.html`). The page of the voyage has a great deal to fetch before it can draw a ship. "Let go" therefore begins at once with a film of the same forty seconds, drawn by the same program from the same place, in five pieces of eight seconds, upright and lying; the ship herself takes over, at the same moment and from the same place, as soon as she is there or somebody touches the picture. It is not used in the rain. Draw it again when anything seen from the quay changes.
- **A bra under everything.** Every woman's clothes are cut over one, or a bikini (David; #1225 has the rule for its own garments). `breast` in `lib/people/anatomy` holds the bust at one height whatever the size or age, and `hung`, which shirts are draped on, goes straight across from one side to the other and falls from there. The back, upper chest and hip are #1225's.

## Skin and brows

How red, brown or pale each part of a face is follows from how much blood and melanin lie there. `flesh()` in `shaders/mesh.frag` works out what light
comes back from both, with published figures (Jacques 2013 for scattering, Prahl's table for haemoglobin, Jensen and others 2001 for what comes out).
A person's own melanin is found from the colour of their skin, so one rule serves every skin: lips are thin skin over a great deal of blood, the nose,
cheeks, lids and knuckles have a little more than the rest, and the brow has less. #1225 does the same for its renderer in Capstan. How much blood lies
where is judged by eye, and nothing here is medical.

Lifting the brows used to move their ends and leave the skin between them still, as #1223 found of its own heads. Frontalis is one sheet, so the lift now
carries the whole of the lower forehead. Grief raises the inner ends of the brows and lets the outer ends droop. The hollow under the cheekbone and the
groove above the lip are shallower, nostrils are dark inside, and the red of the lips reaches the corners of the mouth.

## Where the sea ends

The host lets no sea be drawn where ground stands out of the water. Whatever is made of `GROUND` or `GRASS` is drawn once from straight above into a map of
heights, 6 km square about the eye and 3 m to the texel; the sea's shader leaves out every point where that map has land 0.45 m or more above the water, on all
four sides of it. It is drawn again only when the eye has gone some way or the packs have changed. `shore_sheet` (`capstan/bay.cap`) lays earth under
everything ashore by the coast's own line, so that a gap between a wharf and the land shows earth and not water. The last few metres, down the beach or the
rocks, are still decided by which of the two is in front. `tests/test_shore.py` checks it.

## The river's shore

`tools/data/river.json` holds the shore from the far end of The Strand to Bolte Bridge and back down the east side to Port Melbourne, piece by piece, each with what it is made of: rock bank, sand or wharf. `tools/make_williamstown.py` puts it into `capstan/coast.cap` and `capstan/river_data.cap`, and `capstan/riverside.cap` builds from that. The same file lists the sheds, tanks, stacks, yards of vehicles, cranes, marinas, trees and ships alongside: where each is, which way it lies and how big it is.

- **Where it comes from:** read by eye off aerial pictures on 25 December 2026, with none copied or kept. The way of reading was first checked against the surveyed shore of Victoria Harbour, and agrees with it to about 5 m. It is not survey data and not for navigation.
- **What is new with it:** Greenwich Bay, Sandy Point and the spit at the Warmies; the two training walls that run out from them; Stony Creek backwash; the Maribyrnong as far as the bridges; Swanson, Appleton, Victoria and Webb Docks in their real shapes; Moonee Ponds Creek; the beaches between the groynes at Port Melbourne, and the piles of Princes Pier.
- **Along the banks** (`capstan/riverbank.cap`): jetties, mooring platforms and pipelines, scrub, tugs and workboats, the power line over the river, streets with their traffic, and works of three kinds, brick, flat-roofed and gabled. Newport's hooked breakwater is in the shore.
- **What is not known:** heights, colours and what stands inside a fence are by eye. Every vessel, vehicle and container is invented, and no sign or name of a business is shown. Behind the first rows the sheds are generic.
- **The way down the river:** *Enterprize* and four beacons whose places along the channel were already by eye have moved up to 125 m near the entrance, since the end of the training wall lies where she used to go. Beacons with published positions have not moved.
- **Library:** `lib/buildings/dockside.cap` and `works_sheds.cap` have stacks of containers that draw only the faces that show, ship-to-shore cranes, storage tanks and rows of new vehicles, jetties, pipelines, loading gear and works; `lib/ships/berthed.cap` a car carrier, a bulk carrier, a container ship, a barge and a harbour tug. The renderer in Capstan alone leaves the cargo berths and jetties out.

## Road vehicles

The places of the voyage only note where a vehicle stands, which way it points, what kind it is and its colour (`lib/land/vehicles.cap`). One pack, `street`, then draws them all: each kind is made once and set down wherever a note asks for it.

- **By itself this folder** draws a plain car, van, lorry and bus (`lib/land/plain_vehicles.cap`).
- **With `research/keel-twin`** (#1368) in the tree, `tools/driven.sh` builds `street` again from that library's own code (`capstan/twin_vehicles.cap`): sixteen of its eighteen kinds can be asked for, and those used are hatches, sedans, SUVs, utes, people movers, vans, light trucks, tippers and semi-trailers, about as many of each car as are registered. It is written for a camera a few steps away, at up to 325,000 triangles, so the tool copies its files with coarser nets, shuts the doors and leaves out the cabin. Four levels: about 12,000 triangles round the circle at Gem Pier, 2,800 in Syme Street, 1,000 in the other streets, fewer along the river and on Bolte Bridge.
- **Not in it:** the rows of new cars at Webb Dock and the traffic on the West Gate Bridge, which are still plain blocks. Nothing on the roads moves.

## Spirit of Tasmania I

`capstan/spirit.cap` draws the ferry laid up at Nelson Pier, Williamstown, where she went in October 2026 (Daily Cargo News, 23 October 2026) and was still reported on 19 December, heading 039 degrees. This is a demonstration of Capstan, not affiliated with her owners.

- **Published:** 194.33 m long, 25.0 m broad.
- **By eye, off photographs of her side against that length, to about half a metre:** every deck, band, window and boat, the bridge, funnel and mast. The photographs were looked at and not copied. Which side of the pier she lies on follows the News, which has her taking the berth of *Spirit of Tasmania IV* on its northern side. How far along the pier she is, her lines and the gangway are made up.
- **Left off:** the emblem on her funnel. Her name is in the library's plain letters, not her owners' lettering.
- **With her:** Nelson Pier's crane rails and two white cranes, the dolphin off its end, and the next pier towards the breakwater. Two old wharves that no longer stand have been taken out.

## Yachts

`lib/ships/yacht.cap` draws a sailing yacht from one line:

```c
keelboat(ADAMS_10).painted(0x1C2B45).draw(s, place, heading);     // at her berth, sails stowed
keelboat(SYDNEY_38).sailing(1, 12).heeled(18).draw(s, place, heading);
yacht_new(9000, 3000).draw(s, place, heading);                     // your own: length and beam in mm, the rest in proportion
```

What can be said of a boat reads as words that follow one another: `painted`, `striped`, `covered_in`, `sailing`, `flying`, `on_the_hard`; and, for
someone designing one, `lines`, `ends`, `shape`, `cabin`, `cockpit`, `sails`, `keeled`, `fitted`. `club_boat(n)` gives one of a club's fleet, the same
for the same number. `draw_berthed` and `draw_far` draw the same boat with about 60% and 20% of the triangles.

| Kind | Length, beam, draught (m) | From |
|---|---|---|
| 2.4mR, one person, sailed on equal terms by people with and without disabilities | 4.16, 0.81, 1.0 | class association |
| Flying Fifteen | 6.10, 1.54, 0.76 | not looked up again |
| Etchells | 9.30, 2.13, 1.37 | keelindex.com |
| Bluebird 22 | 6.71, 2.23, 1.17 | sailwiki.org |
| YW Diamond, hard chined, built of plywood | 9.18, 2.03, 1.30 | Wikipedia |
| Adams 10 | 10.06, 2.64, 1.8 | listings and class pages |
| Sydney 38 | 11.74, 3.75, 2.65 | Wikipedia; its sail plan too |
| 34 ft cruiser | 10.40, 3.45, 1.85 | no one design |
| 12 Metre of 1983, with a winged keel | 19.21, 3.64, 2.72 | *Australia II*'s figures, Wikipedia |
| America's Cup foiler, to the AC75 rule | 20.7, 5.0, up to 5.0; mast 26.5 | class rule, by way of Sail-World and Wikipedia |

The rest are general types and nobody's designs: S80, couta boat, long-keeled cruiser, double-ender, ketch, pilothouse sloop, cruising catamaran, flybridge
cruiser, sports cruiser, half-cabin boat and trawler. `club_boat(n)` mixes them all; `yard_boat(n)` gives a boat for the hard, with her keel showing. Cruising boats
collect biminis, solar arches, tenders, ensigns and wind generators (`carrying`).

`lib/ships/patrol.cap` is the Water Police's catamaran *VP01*: 16.7 × 6.0 × 0.82 m, bare aluminium, by the figures of Q-West of Whanganui, New Zealand, who built her,
and by eye from their photographs. The force's badge is left off. She is berthed at the end of a yacht club arm; which berth is really hers is not known here.

Between those figures the shapes are by eye. They are not the builders' lines, and carry no makers', teams' or sponsors' marks. A foiler has a mainsail
of two skins, a wing mast, and two arms, the one to leeward down.

Boats stand ashore on cradles in the boatyard and round the yacht club's lawn, one of them in the slings of a travelling hoist. The Royal Yacht Club of Victoria's arms, the marinas round it, its hardstand, the moorings and Docklands are berthed with these; which boat lies where is
invented. The yearbooks name the Adams 10 and the Sydney 38 among the boats raced there, and the club's by-laws the 2.4mR and the Flying Fifteen. The Cup
boat and a 2.4mR are out sailing in Hobsons Bay (`capstan/regatta.cap`). The Cup boat does 25 knots, gentle for her; no regard is had to speed limits in
the bay. Neither throws spray or leaves a wake yet.

Flags ashore and on ships at their berths all fly from the voyage's northerly. *Castlemaine* wears the Red Ensign aft, the Australian flag forward, and
from her yard the signal U W: I wish you a pleasant voyage. Which flags she really wears was not looked up.
