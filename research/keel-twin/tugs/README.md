# Wattle, steam tug, 1933

A drawing of the ship herself, not a replica: she lies in Melbourne, in the care of the Bay Steamers Maritime Museum. This is
unofficial, made from published sources, and is not for navigation or engineering.

| File | What it holds |
| --- | --- |
| `../lib/sail/plan.cap` | a hull from a profile plan, read off station by station, for any ship whose plan is published |
| `wattle.cap` | the ship outside: plating, wheelhouse, funnel, deck gear, canopy |
| `wattle_engine.cap` | her engine and engine room, at any point of a turn |
| `wattle_crew.cap` | where each of her four people works, what each hand is round, and putting them aboard |
| `../people/tug_hands.cap` | the four people themselves, made from Keel's shared classes of people (`research/keel-athletes`) |
| `crew_down.sh` | makes the four and writes them down as tables, `hand0.csv` to `hand3.csv` |
| `check.sh` | builds the programs and runs the checks; it checks the crew too if you give it a directory with their tables |

`tug_photo` draws the ship, `tug_engine` her engine, and `tug_engine_film` the engine turning over, 48 frames to a revolution.

## Her crew

The people are not drawn here. They are made by Keel's shared classes, with their faces, hands and hair, and only their clothes, their
places and what they hold are Wattle's. When those classes get better, run these again and the crew get better with them:

```
PEOPLE_TREE=/path/to/a/tree/with/keel-athletes research/keel-twin/tugs/crew_down.sh DIR      # some five minutes, two at a time
cd DIR; .../build/tug_crew_checks; .../build/tug_photo 7                                      # both read the tables from where they are run
```

`tug_crew_checks where` says where each hand has to be, measured off the ship, in the way `tug_hands` wants it said. The checks look at
the skin and clothes themselves: each sole on the planks under it, hands on what they hold, and nobody through anything.

## Where it comes from

- **Printed** (tugwattle.org.au/technical.php): length, breadth, draught, 44 frames at 20 inches, displacement; cylinders of 349 and
  787 mm by 508 mm stroke, Stephenson's link gear, 132 turns a minute; the boiler's size.
- **Measured off her profile plan** (offshorespecialistships.com/wattle-vr-tour): sheer, deck line, houses, funnel, mast; where the
  cylinders, valves, castings, bed, shaft, thrust collars and boiler stand.
- **By eye from photographs** (looked at only; none is kept here): colours, deck fittings, wheelhouse, canopy, the columns in front of
  the engine, rods, guards, rails, gauges, condenser, pump, pipes and boiler front.

## What is only likely

- The shape of the hull between keel and deck: the plan shows no sections. She displaces 138 t at the plan's waterline, against 120
  printed for her empty.
- The length of the connecting and eccentric rods, the throw of the eccentrics, the angle between the cranks (a right angle here), which
  way she turns, and how thick everything is.
- The plan and the photographs differ on the engine's front: the photographs show three slim columns, and they are followed.
- Inside the engine room, the deck is lifted off and the starboard side cut down so that it can be seen. The pumps, tanks and pipes on
  that side are left out, and so is most of the small pipework. The inside of the cylinders is not drawn.
