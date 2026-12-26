# Keel tour

**Status:** research prototype for Keel, stacked on #1381 (stadiums) with #1367 (people) joined in, and drawing the riders and bicycles of `research/keel-cycle`. Not a supported contract. The simulation, the renderer and every picture are Capstan; `land/` is Python that only downloads open data and writes one file.

A mountain stage: the climb of Alpe d'Huez as it is, and an invented race of 160 riders up it in the light of the morning of 24 July 2026.

![Alongside the head of the race](images/alongside.jpg)

![From ahead of the bunch](images/ahead.jpg)

| Library | What it does |
|---|---|
| `lib/mountain` | Reads `climb.land` and lays it on the ground of `keel-twin`'s `land/relief` |
| `lib/race` | **The race.** What each rider can hold and has in reserve, gravity, rolling, the air and how much of it those in front take away; who follows, who attacks, who is dropped; where each is on the road. |
| `lib/peloton` | A rider and bicycle as they are at a moment: legs where the crank is, wheels turned as far as they have rolled, sitting or standing, leaning in a bend, in the colours of the team |
| `lib/roadside` | The crowd, denser towards the bends and the top; flags; names painted on the road |
| `lib/plants` | Broadleaf and conifer trees where the survey found trees, as high as it found them; grass, rocks |
| `lib/village` | The 1,944 buildings, as plain houses |
| `lib/shots` | Six cameras, and a picture cleaned for people in the open air |

## The race

Time goes in steps of 40 ms, one picture of a film. Only `moves` in `lib/race` changes where a rider is, and it lets nobody into a place that somebody has or off the tarmac, so riders cannot pass through each other: the checks look at every rider every second for twenty minutes and find none that touch. The room each is given, 79 cm, is measured from the drawn bodies, which are 75 cm across at the elbows. A rider's effort is what their own critical power and reserve allow; when the reserve is gone they can do no more than hold.

| | Here | Published |
|---|---|---|
| The length of the climb | 13.99 km | 13.8 km |
| Bend 1 | 1,713 m | 1,713 m |
| The favourites' time | about 42 minutes | see `SOURCES.md` |
| Drag deep in a bunch, of a rider alone | 8 or 9 in 100 | 5 to 10 in 100 |

One place, at the head of the bunch, is kept for a guest who has said yes to being drawn and brings files of their own (`guest0_60000.kfm` and the rest). Until those are there an invented rider has it, and everyone else is always invented.

## Making it

    research/keel-tour/land/cut.py fetch FOLDER; research/keel-tour/land/cut.py cut FOLDER RUN/climb.land     # once
    cd RUN     # which also holds crowd_0.kfn to crowd_11.kfn (keel-athletes/crowd) and man0_60000.kfm and the rest (keel-cycle)
    research/keel-tour/draft.sh tour_shot; research/keel-tour/draft.sh tour_film
    research/keel-tour/picture.sh out.png 1920 1080 research/keel-tour/build/tour_shot 1 5 40 1920 1080 16 @
    research/keel-tour/film.sh out.mp4 1 5 960 540 8 0 125

`programs/tour_crowd SEED SHOT PICTURE` looks at every two people near each other in a shot, crowd and riders and bicycles, by the surfaces that are drawn, and finds none that go through each other in the shots it has been run on (0, 1, 3, 4 and 5).

`check.sh` builds everything with the native compiler and runs the checks; they need no download. A picture at 1280 by 720 takes about two minutes on four processors and 4.3 GB for each program.

## What is not right yet

- Nobody falls. Riders give way to each other in time, so there is nothing yet for the physics of a crash to work on.
- No motorcycles, team cars or barriers near the finish. The camera that rides with the race has no motorcycle under it.
- Eight builds of rider make up the 160, in twenty strips. Their faces are not yet like photographs of faces.
- The crowd stands still but for the arms, and does not lean into the road or run beside the riders.
- Houses are plain blocks with roofs. The road's own signs at the bends are left out.
- One stage, and one hour of one day. How strong the riders are, and how many people come, are supposed.
