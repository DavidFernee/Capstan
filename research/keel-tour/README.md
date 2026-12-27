# Keel tour

**Status:** research prototype for Keel, stacked on #1381 (stadiums) with #1367 (people, at 1af4743b6) joined in, and drawing the riders and bicycles of `research/keel-cycle`. Not a supported contract. The simulation, the renderer and every picture are Capstan; `land/` is Python that only downloads open data and writes one file.

A mountain stage: the climb of Alpe d'Huez as it is, and an invented race of 160 riders up it in the light of the morning of 24 July 2026.

![Alongside the head of the race](images/alongside.jpg)

![From ahead of the bunch](images/ahead.jpg)

![The team cars behind](images/cars.jpg)

| Library | What it does |
|---|---|
| `lib/mountain` | Reads `climb.land` and lays it on the ground of `keel-twin`'s `land/relief` |
| `lib/race` | **The race.** What each rider can hold and has in reserve, gravity, rolling, the air and how much of it those in front take away; who follows, who attacks, who is dropped; where each is on the road. |
| `lib/peloton` | A rider and bicycle as they are at a moment: legs where the crank is, wheels turned as far as they have rolled, sitting or standing, leaning in a bend, in the colours of the team |
| `lib/roadside` | The crowd, denser towards the bends and the top; flags; names painted on the road |
| `lib/plants` | Broadleaf and conifer trees where the survey found trees, as high as it found them; grass, rocks |
| `lib/convoy` | What drives with the race: motorcycles with a pilot and a camera, a car with spares behind the breakaway, ten team cars with bicycles on their roofs behind the favourites. All to published sizes from `keel-twin`, none with a maker's or a sponsor's name |
| `lib/village` | The 1,944 buildings, as plain houses |
| `lib/shots` | Eight cameras, and a picture cleaned for people in the open air |

## The race

Time goes in steps of 40 ms, one picture of a film. Only `moves` in `lib/race` changes where a rider is, and it lets nobody into a place that somebody has or off the tarmac, so riders cannot pass through each other: the checks look at every rider every second for twenty minutes and find none that touch. The room each is given, 79 cm, is measured from the drawn bodies, which are 75 cm across at the elbows. A bunch is a lattice of diamonds, as the published study of real ones found, and not rows. Motorcycles and cars keep clear of every rider and of each other in the same way, and give up their place where the road narrows; the checks hold them to it. A rider's effort is what their own critical power and reserve allow; when the reserve is gone they can do no more than hold.

| | Here | Published |
|---|---|---|
| The length of the climb | 13.99 km | 13.8 km |
| Bend 1 | 1,713 m | 1,713 m |
| The favourites' time | about 42 minutes | see `SOURCES.md` |
| Drag deep in a bunch, of a rider alone | 8 or 9 in 100 | 5 to 10 in 100 |

One place, at the head of the bunch, is kept for a guest who has said yes to being drawn and brings files of their own (`guest0_60000.kfm` and the rest). Until those are there an invented rider has it, and everyone else is always invented.

## Making it

    research/keel-tour/land/cut.py fetch FOLDER; research/keel-tour/land/cut.py cut FOLDER RUN/climb.land     # once
    OUTFITS=CLOTHES research/keel-sport/programs/crowd.sh RUN      # the twenty-four spectators every sport shares (keel-athletes/crowd), in outfits cut by keel-modern; WRITE_FAN names the built program
    research/keel-tour/convoy/build_driver.sh CHECKOUT; research/keel-tour/convoy/build_vehicle.sh CHECKOUT   # the motorcycles' crews and the vehicles: each says in its first lines which branch it needs
    cd RUN     # which also holds crowd_0.kfn to crowd_23.kfn, and crowd_0_near.kfn and the rest for close to (keel-athletes/crowd), and man0_60000.kfm and the rest (keel-cycle)
    research/keel-tour/draft.sh tour_shot; research/keel-tour/draft.sh tour_film
    research/keel-tour/picture.sh out.png 1920 1080 research/keel-tour/build/tour_shot 1 5 40 1920 1080 16 @
    research/keel-tour/film.sh out.mp4 1 5 960 540 8 0 125

`programs/tour_crowd SEED SHOT PICTURE` looks at every two people near each other in a shot, crowd and riders and bicycles, by the surfaces that are drawn, vehicles too, and finds none that go through each other in any of the eight at picture 60 of seed 1.

Everybody drawn is a person of the shared bodies (`keel-athletes`, with their faces, hair and hands): the riders by way of `keel-cycle`, the crowd by way of `keel-athletes/crowd`, the crews by way of `convoy/leathers`. Only clothes and poses are this library's own. They come as files, so when those bodies change the files must be written again.

`check.sh` builds everything with the native compiler and runs the checks; they need no download. A picture at 1280 by 720 takes about two minutes on four processors and 4.3 GB for each program.

## What is not right yet

- Nobody falls. Riders give way to each other in time, so there is nothing yet for the physics of a crash to work on.
- No barriers near the finish, where the cars turn off 200 m before the line. Those in the cars are there but hardly seen: sunlight does not come through the glass. A motorcycle gives no shelter to a rider behind it.
- The pictures have not been set beside photographs of the race.
- Eight builds of rider make up the 160, in twenty strips. Their faces are not yet like photographs of faces.
- The crowd stands still but for the arms, and does not lean into the road or run beside the riders.
- Houses are plain blocks with roofs. The road's own signs at the bends are left out.
- One stage, and one hour of one day. How strong the riders are, and how many people come, are supposed.
