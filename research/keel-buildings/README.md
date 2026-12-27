# Keel buildings

Walls, roofs, windows and frames that dent, tear, shatter and fall down when something hits them, for the games. It runs on the shared engine
(`research/keel-physics`) and has no physics of its own beyond how things break and how they are fixed together.

It is a research prototype for games. It is not for engineering, safety or any real building.

## Using it

    World w=...;                                              // the engine's, stepped 240 to 480 times a second
    Building b=house(w,TIN_SHED,x,z,foot,half_x,half_z,turn,tall);
    b.striker(body,newtons,soft);                             // each thing that may hit it, and what force crushes that thing
    b.crumples(hx,hy,hz,a,b2,most);                           // the striker just named is a vehicle: its front folds, by this crush law, no further than `most`
    if(b.awake>0||b.near()){b.before();}  w.step();           // each step

Kinds: `TIN_SHED`, `TIMBER_HOUSE`, `BRICK_HOUSE`, `CONCRETE_HALL`, `GLASS_HOUSE`. `house_on(w,kind,corners,foot,tall)` makes one from an outline on a map, of any
shape, with a flat roof. Where the pieces are: `b.pieces[i].on` and `b.piece(i)`. Which fixings still hold: `b.ties[k].on`. Dents, holes and cracks to draw are in
`b.marks`, and what has just broken, for noise and dust, in `b.sounds`. The heads of `lib/building.cap` and `lib/houses.cap` say the rest.

A building is 28 to 50 pieces. All of them stand still until something is about to touch them; a building nobody is near costs one distance check a step.

## How it works

- **What the blow does** is worked out from the material before the thing arrives: it goes through and leaves a hole, or the glass shatters, the brickwork topples, the
  post bends or snaps, or the piece is set loose. The thing that hit loses the energy that took.
- **Fixings** pull, press and twist up to a limit, stretch, and let go. Each also lets go of a piece turned more than 80 degrees from how it was fixed.
- **The rest comes down** as far as it must: a piece is woken when its fixings are pulled harder than it stands, or when one that carried it goes.

- **What comes off** is loose bits, each with its own shape and weight: whole and half bricks, tiles, splinters of board, lumps of concrete, sheared strips of tin,
  shards of glass. They fall, bounce, knock each other and come to rest; a shard that lands hard breaks again (`lib/crumbs.cap`). A pane struck gently enough holds.
- **A vehicle's front** is twelve strips that fold where they are pressed, by the project's one crush law (`research/keel-physics/lib/clash.cap`), and drag their neighbours
  along. The energy that takes is taken from the vehicle.

## A struck pillar

`lib/pillar.cap` is a post of reinforced concrete, square or round, that takes paint, chips along its edges, cracks across and aslant, bursts its cover off its steel and at last
gives way, by how hard and how high it is pushed. `lib/rubble.cap` drops what came off as loose bodies and `draw/pillar_seen.cap` draws it all for Keel's renderers.
`programs/pillar_photo.cap` runs the red hatch into one. At 50 km/h she pushes a 300 mm pillar with 443 kN, which is more than it holds; a 500 mm one only chips and cracks.
By itself that pillar never moves, so `p.state==GIVES` means that the real one would have. `lib/upright.cap` stands one in a World, where it does: it leans on its steel, is cut through
aslant near its foot and falls still tied on by its bars, or is torn out of the ground. `lone_pillar` in `lib/houses.cap` makes a World's building of one, 300 mm square and 3.2 m tall,
and it is the sixth choice on the page. A car stops against it at 60 km/h and cuts it through at 100; a truck of eight tonnes takes it with it at 60.

## Checks

`research/keel-buildings/check.sh`, about half a minute. For each kind of building: let go all at once it stands by itself; neither a person nor a football knocks it down; 1,200 kg at 45 m/s down on to
the roof breaks it (a tin shed loses 24 of its 38 pieces); the wreckage comes to rest; the total energy never rises by more than 0.2 per cent of the blow in a step (0.1 at
worst so far); the same crash comes out the same to the last bit. `pillar_checks` strikes a pillar harder and harder,
and `upright_checks` sends cars, a truck, balls and an aircraft into a standing one: the energy never rises by more than 0.4 kJ, nothing goes into the pillar, and every loose bit of every building lies on the ground and not under it. Then `strength_trials` compares with published tests: see [STRENGTHS.md](STRENGTHS.md).

`web/sweep.mjs` sends every thing into every building from three sides at three speeds, 432 crashes, and looks for any that stops the physics or sinks into the ground.

## The page

`web/build.sh` leaves a page in `build/page` where a car, tipper, light aircraft, wrecking ball, timber or football can be sent into each building or into a pillar. The physics runs as
WebAssembly beside the page and is recorded as it goes, so that it can be played slowly or again. The hardest sixtieth of a second takes 20 to 34 ms here, and four seconds
of crash take one to three. No phone has been timed.

The car and tipper are the shapes of `research/keel-twin`, thinned out for a phone by `web/vehicles.py`, which needs numpy and fast-simplification to build the page and
nothing to show it. The aircraft is drawn by eye and is no particular type.

## What it does not do

- Pieces are stiff. A sheet creases, curls and dents only in the drawing; in the physics it folds along one line, and a hole is square.
- Only the front of a vehicle folds, not its sides or roof. A car's glass does not break.
- The light aircraft (`lib/craft.cap`) is ten stiff parts. The engine is pushed in on its mount, the cabin's front folds, the tail cone buckles, hangs by its skin
  and parts, and wings, tailplane, fin and wheels bend or tear off. It throws off propeller blades, cowl, doors, windows and torn sheet, and fuel runs out of a torn
  wing. The torn and puckered skin is only in the drawing. The fuel does not burn, and nobody is aboard. `programs/craft_checks.cap` sets it down as NASA set down three
  real ones in 2015: the same parts go in the first and third; in the second ours keeps the wing that theirs lost, and neither of ours turns over as theirs did on soil.
- Strengths of fixings, and of brick and concrete against a blow, are guesses.
- No published test of a car or a wrecking ball against a whole building has been found to compare with.

## Three small changes to the engine

- `world.cap`: two bodies of the same `crew` no longer push each other apart, as its own comment already said.
- `body.cap`, `not_across`: a touch far off to the side of a long thin body could turn it faster than the engine counts, which stopped the program. It is now taken nearer
  in. Only touches that came within half of that limit are changed.
- `body.cap`, `fastest`: nothing longer than 1.5 m from its centre to its end is set turning so fast that its ends pass 1,700 m/s, which the engine could not count either.
