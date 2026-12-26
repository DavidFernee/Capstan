# Keel buildings

Walls, roofs, windows and frames that dent, tear, shatter and fall down when something hits them, for the games. It runs on the shared engine
(`research/keel-physics`) and has no physics of its own beyond how things break and how they are fixed together.

It is a research prototype for games. It is not for engineering, safety or any real building.

## Using it

    World w=...;                                              // the engine's, stepped 240 to 480 times a second
    Building b=house(w,TIN_SHED,x,z,foot,half_x,half_z,turn,tall);
    b.striker(body,newtons,soft);                             // each thing that may hit it, and what force crushes that thing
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

## Checks

`research/keel-buildings/check.sh`, about half a minute. For each kind of building: let go all at once it stands by itself; neither a person nor a football knocks it down; 1,200 kg at 45 m/s down on to
the roof breaks it (a tin shed loses 24 of its 38 pieces); the wreckage comes to rest; the total energy never rises by more than 0.2 per cent of the blow in a step (0.1 at
worst so far); the same crash comes out the same to the last bit. Then `strength_trials` compares with published tests: see [STRENGTHS.md](STRENGTHS.md).

`web/sweep.mjs` sends every thing into every building from three sides at three speeds, 270 crashes, and looks for any that stops the physics or sinks into the ground.

## The page

`web/build.sh` leaves a page in `build/page` where a car, truck, light aircraft, wrecking ball, timber or football can be sent into each building. The physics runs as
WebAssembly beside the page and is recorded as it goes, so that it can be played slowly or again. Here 8 steps (a sixtieth of a second) took 0.2 to 12.4 ms at the median and 37 ms at
worst, a truck into the brick house. No phone has been timed.

## What it does not do

- Pieces are stiff. A sheet folds along one line and does not crumple, and a hole is square.
- The car, truck and aircraft do not crumple, and the aircraft has no wings. The physics thread's crumpling cars and trains are not joined to this yet.
- Strengths of fixings, and of brick and concrete against a blow, are guesses.
- No published test of a car or a wrecking ball against a whole building has been found to compare with.

## Two small changes to the engine

- `world.cap`: two bodies of the same `crew` no longer push each other apart, as its own comment already said.
- `body.cap`, `not_across`: a touch far off to the side of a long thin body could turn it faster than the engine counts, which stopped the program. It is now taken nearer
  in. Only touches that came within half of that limit are changed.
