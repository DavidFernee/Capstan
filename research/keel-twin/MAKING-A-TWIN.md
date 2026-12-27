# Making a twin quickly

Each twin should make the next one cheaper. This page says which part to reuse for each step, what earlier twins taught, and how to record what a new one cost. Add to it whenever a twin goes in.

## The steps

| Step | Reuse | Write yourself |
|---|---|---|
| 1. Say what it may not hold | `SCOPE.md` | A line there, if this kind of thing is new |
| 2. Gather figures | `lib/science/evidence`: `Published`, `Assumed`, `Estimated`, `Simulated`. The compiler refuses a guess passed off as published | One entry a type, each figure with who printed it, and the page in `SOURCES.md` |
| 3. Draw the shape | Ships: `lib/yard`. Aircraft: `lib/air/hangar` and `airframe`. Road vehicles: `lib/land/coachwork`, `wheels`, `cabin`, `motorcar`. Army vehicles: `lib/land/plates`, `running` | One short description a type |
| 4. Stand it on the ground | `lib/air/undercarriage` and `standing`, `lib/land/ride`; places: `lib/land/airfield`, `airport`, `ground` | Wheel places and loads |
| 5. Foretell something published | `lib/air/flight`, `lib/ship/resistance`, `lib/land/duty` | Nothing tuned: fix the constants first, then look at the answer |
| 6. Check it | A `*_checks` program: size against the published figures, wheels on the ground, nothing inside out | The published figures to hold it to |
| 7. Picture it | `lib/render/path`, `clean`, `coats`, `decals` | A small `*_photo` program |

Materials with their sources are in `research/keel-materials`, and a rigid-body engine in `research/keel-physics`. Aircraft and road vehicles here do not take their strengths from the first yet: a coat of paint in `lib/render/coats` is a look, not a material.

## What each kind costs

| Kind | One more of its kind needs |
|---|---|
| Airliner | One line of published figures and one row of 43 numbers in `civil/airliners` |
| Airport | A short list in `civil/airports`: runway ends, taxiways, aprons, buildings, water |
| Car, ute or van | One entry in `road/fleet` and about 1,400 characters in `road/shapes` |
| Ship | See `PROGRAMME.md`, *Libraries first* |

Hours were not recorded for any of these. For the next ones, note them here: hours to gather figures, hours to draw, and which library had to grow.

## What went wrong, and what to do instead

- **A family needs a generator, not a drawing.** Twenty-five airliners came from one description filled in 25 times. Draw the second of a kind by hand only if there will not be a third.
- **Foretell before you tune.** The airliners' range came out 18% long, 19% long and 5% short. Left as they were, those errors point at what is missing (drag near the speed of sound); tuned away, they would have hidden it.
- **Sources disagree.** Say so in `SOURCES.md` and give both figures; do not average them.
- **Names are shared by the whole program**, private ones too. `outline`, `TOWN`, `Weather`, `Room` and `furnish` have each been used twice by different work. Begin a new library's names with its own word (`liner_`, `coach_`).
- **A program may hold 250,000 parts.** Keep data (`civil`, `road`, `navy`) apart from libraries, and list in `sources.sh` only what a program uses. When a program passes the limit, take out what it never asks for, as `DRESSED` does.
- **Keep a library's pieces apart from its scenes.** The furniture's workshops could not be used beside a horse until their rooms, which need a camera and lights, had a file of their own.
- **Join often.** Three lanes changed the renderer (flames, glass, dry ground), each passing its own checks. Only building them together showed the clashes above.
- **Check that a body could do it.** Somebody got into the Black Hawk with every hand and foot where it was sent and nothing passed through, and it still could not be done: a hip bent 154 degrees. Run `lib/land/able` on any movement. Then try it on the tallest and the smallest; what fits one often fails the other. When it fails, print the limb, the place and the time for the tallest, the smallest and one between, and move one key at a time: a hand 350 to 600 mm from the shoulder and in front of it can be held steadily, and one nearer makes the elbow drop through whatever is beside it.
- **Give the solver a hint where a leg or an arm lies level.** A knee whose foot is held straight out in front has no "forwards" left to bend to, and falls out to the side.
- **Great churches are one section used four times.** `buildings/aisled` makes nave, transepts and choir from five numbers; only the crossing, the spires and the chapels are new.
- **St Paul's followed St Patrick's in about a quarter of an hour of writing.** The library had to grow by an arm without aisles (`limb`), a pair of front towers (`pair`), a crossing, and `striped`, which cuts any finished wall into courses of two stones, so windows and arches need no thought.
- **Look for the architect's own drawing first.** The Old Treasury was first drawn from words alone, and had to be redrawn when Clark's drawing of 1859 turned up on Wikimedia Commons: one flat front gives every window, arch and height in proportion, and one door gives a scale to try.
- **A street grid gives lengths for nothing.** No source gave the length of the Royal Arcade, but it runs from street to street, and the width of Melbourne's blocks and streets is published.
- **Ask for the conservation plan.** The Register's page gave no size for the Rialto. The owner's conservation plan and design report, which Heritage Victoria publishes with each permit, gave its frontage, depth, storeys, balconies and floor levels. Search for a building's name with "conservation management plan" before calling it an outline.
- **A tall front is glass with ribs before it, not a wall with holes.** `manchester_unity` hangs one sheet of glass, then bands, then ribs: four hundred windows in eight lines. A wall with holes (`lined`) takes its openings from left to right and one to an upright strip; out of order, a door is quietly walled up, and the walker finds it.
- **A bridge is one span used three times.** `princes_bridge` draws one arched girder, and everything else repeats. The walker can now set out from a place (`go_from`), because nothing around a river is level ground.
- **Two big fronts took minutes each.** Parliament House and Flinders Street Station came from `builder`, `civic` and `round`. New for the next ones is `buildings/orders`: Roman Doric columns, pilasters and an entablature with its triglyphs, for town halls, banks and post offices. With `tier` (a storey of arches between columns of any of three orders), `pediment`, `mansard` and `clock_face`, the Town Hall and the General Post Office followed in one sitting. `buildings/fronts` (a storey of like windows, the same round a block, hoods, parapets with urns, lamp posts) then made the Old Treasury, the State Library's front and Government House in one go, a few thousand characters each.
- **Let the physics check what was guessed.** Nobody publishes the Scenic Railway's heights, only its length, its highest point and its top speed. `buildings/scenic` lets a train go at the top: with the length and the height right, it comes to 58 km/h by itself where 60 is published, gets home, and never lifts a rider off the seat. A wrong profile fails one of those.
- **Two laps side by side must cross once.** A closed line that goes round twice changes places with itself. `scenic` does it where the first lap is highest, so that the second passes under.
- **A painted surface wants patches cut finer only where the paint changes.** Luna Park's face is one skin of 15,000 patches; those a line of paint crosses are cut in twenty-five. One group of smooth triangles may have no more than 65,535 corners, and a scene that has more is simply not made.
- **An old trade journal may hold the size that no register does.** Neither the Register nor the parliament's own pages gave one figure for the portico. A Dublin builders' paper gave its length, depth, height and the thickness of its columns.
- **Build through C to look, natively to check.** `capstanc build`, then `tools/capstan-cc -O2 -Iruntime`, draws the same picture several times sooner than the native compiler's program.
- **Two libraries too big for one program can meet in a table.** `people/written_down` makes one of the people of `research/keel-athletes` and writes down their head, neck and hands as whole numbers; `land/somebody` reads them back, believing none of it, and hangs them on a boarding's bones. `yard/aboard` does the same for whole people on a ship's deck.
- **A program that is full takes a stand-in for what it never draws.** `twin/no_ship`, `yard/no_fittings`, `yard/no_made`, `land/no_airfield` and `buildings/no_buildings` have the names the rest asks for and nothing behind them. See `DRESSED` in `sources.sh`. To find what to leave out, take one file away at a time and see whether the program still fits.
- **When shared people change size, motions made for them fail.** Run `boarding_checks` after any change to `crew_build` in keel-k7. Measure a free hand from the shoulder and not from the chest, a step from the leg, and a hand put down from the width of the shoulders: then the next change of size mostly looks after itself. And look at their backs: a shared shirt may carry another ship's name.
- **Dress somebody before you call a movement right.** Joints can pass every check while the flesh sinks 4 cm into a seat and a helmet goes through the roof. `attired_report` finds both. Leave 5 cm more over a head that wears a helmet, and count a seated hip 16 cm above the seat.
- **Test with rays before looking.** Rain falling through a roof found hairline cracks at the reading room's corners that no picture showed.
- **Hang everything on `land/moving` from the start.** Nine emergency vehicles open, tilt, slide and raise through one list of parts, so one check tries every door of all nine, and a new vehicle needs no new code to open.
- **Draw a tank from its litres.** `Rescue.tank` works out the length. The first ambulance had a tank inside a front wheel, and the check found it before anybody looked.
- **Two printed limits can give a third figure.** The ladder platform's two reaches with two loads fix one overturning moment, and that says how far apart her feet must stand.
- **One movement, many cars: write it from the car's own numbers and search for the rest.** `land/kerbside` is written from the seat, sill, handle, belt and roof edge, and fits a new car to within a few centimetres. `kerbside_find KIND LEAF 750` finds those in about two minutes, for all eight people at once. Search with the same fineness that the check uses: a search that looked ten times a second kept missing brushes that the check, at twenty, found.
- **When everybody fails in the same place, the movement is wrong, not the numbers.** Every head brushed the roof edge until the neck was allowed to bend; then the search went three to ten times lower.
- **To give somebody more time, slow the clock, not their limbs.** Stretching each limb's own moments shifts them against one another, and a boot that cleared the door no longer does. `Boarding.slower` slows everything at once.
- **A mark on the way is not a hold.** A test that forgives a hand its brushes while it holds something must know a hold from a point passed. Ours did not, and hid eight small touches.
- **People find what is wrong with a car.** Walking through a bus's doors found a painted stripe and an 8 mm strip across the doorway. Reaching for bonnets found them opening beyond a short person's reach.
- **Read the curves off a drawing before drawing anything.** The ambulance's first nose was by eye and looked like another van. Forty points read off one page of the maker's drawing put right the nose, the glass and the doors in one go.
- **Markings are most of what the eye knows a service vehicle by.** Bands are cut out of one another (`land/bodywork`), later ones on top, so they may be laid over each other in any number.
- **Light the room.** A van's back looked wrong until its ceiling lamps were on (`strip_lamp`) and the eye was let open to the room (`indoors`). None of the fittings had changed.
- **Nothing on a road is clean.** `worn_at(middle,half sizes,ROAD_FILM,much)` in `eye.worn` lays spray, rain runs and dust on a vehicle's outside and leaves her cabin alone. About 700 is a week without washing.
- **A material is a number, and everybody draws from the same hundred.** Two lines of work had both used 62 to 71, one for weatherboard and cobbles and the other for skin, seats and grass. Nothing says so when they are built; a wall is just drawn as a face. Take a free number from the table below, and write it there.
- **A clash that is renamed can still go wrong.** Horses and footballs each had a `HIDE`. With the horses' renamed, a check elsewhere still said `HIDE`, compiled, and looked for football leather on a horse. After renaming, search every folder for the old name, not only the files that would not build.
- **Join crowded lines word by word.** Lines here are long, so two branches that change different words of one line look like a clash. Compare by word and most of those join themselves; what is left is what a person should choose.
- **Keep a choice as a number in a thing that is stored.** The compiler wants every choice that comes back from a function to be looked at. A horse, a body in the physics or a published figure that keeps an `enum` inside then cannot be put down until somebody has asked it. Store the number and give the choice back from a function (`pace_of`, `form()`, `Published.give`).

## Whose number is it?

Materials, as the renderer knows them. 0 to 39 are the K7's (`keel-k7/lib/materials`).

| Numbers | What | Where |
| --- | --- | --- |
| 40 to 46, 79 to 90 | paint, tyres, weld edges, glass, lamps, mirrors | `lib/render/coats` |
| 45 to 48 on animals only | coat, horn, eye, mane: horses are drawn by `render/land`, which has no vehicles in it | `lib/animal/body` |
| 47 to 61, 70 to 75, 77, 94 | stone, brick, iron, concrete, boards, tiles, cobbles, weatherboard, logs, sawn granite | `lib/buildings/fabric` |
| 62 to 69 | skin, kit, seats, a crowd, grass, leather, boards that shine or show a picture | `lib/render/kit` |
| 76 | a floodlight's face | `lib/render/floods` |
| 91 to 93 | theatres (draft pull request 1385) | theirs |
| 95 | metal that glows with heat | `lib/render/flame` |
| 120 to 126 | tread plate, reflective tape, concrete yard, mown verge, ribbed steel, bark, a lit lamp | `lib/render/coats` |
| 78, 96 to 99 | free | |

On 27 December 2026 these moved, to make room for people and kit: cobbles 62 to 70, weatherboard 63 to 71, pressed metal 64 to 72, shingles 65 to 73, logs 66 to 74, floated render 67 to 75, drop slabs 68 to 77, weld edges 69 to 79, red-hot metal 70 to 95 and sawn granite 71 to 94. A shader outside Capstan that has the old numbers written in it needs the new ones.
