# Keel cycle

A road bicycle that works, and people who ride it. Nothing about a ride is placed by hand: the chain pulls, the tyres grip, and the
rider balances, steers, picks gears, pedals and brakes. Everything is written in Capstan, with whole numbers only.

```
research/keel-cycle/check.sh             builds it all and measures it: about twelve minutes on four cores
research/keel-cycle/pictures.sh stills   pictures; `film` draws a ride, in about an hour
```

## What is here

| File | What it does |
| --- | --- |
| `lib/sizes` | The measurements of two bicycles: `road_bike()` and `plain_bike()` |
| `lib/drive` | Chain, two rings, sprockets, both derailleurs, freewheel. A shift waits for a tooth to pick the chain up, link by link |
| `lib/pace` | Speed, power, gears and cadence without the engine, for many riders at once |
| `lib/upright` | The whole bicycle on Keel's physics engine: frame, fork and two wheels on joints, with tyres and brakes |
| `lib/paper` | The published linear equations of a bicycle, only to check `upright` against |
| `lib/cyclist` | Somebody who rides it |
| `lib/ability` | What somebody's own body and training let them do, and where their weight is |
| `lib/parts`, `lib/chain` | The bicycle to look at, and its chain laid tooth by tooth as the drive has it |
| `lib/saddled` | One of Keel's athletes fitted to the bicycle, dressed and in place, in the saddle or standing |
| `lib/written` | A rider and a bicycle written to files, for a program that cannot hold this library: 48 poses round the pedals, and how each muscle swells in them |

The riders are Keel's own people: bodies, faces and hands come from `keel-athletes`, so what gets better there gets better here. Only the
kit, the shoes, the helmet and how a body fits a bicycle are made in this folder.

`programs/ride` works out a ride and writes it down; `programs/film` draws it. They are two programs because one with the engine and
the people is past the compiler's limit on size.

## How true it is

The checks print what they measured. In short:

- **Balance.** Knocked and left alone at 3.5, 5 and 8 m/s, the bicycle on the engine leans and steers within 9 parts in 1,000 of the
  linear equations of Meijaard and others (2007), for the bicycle that paper defines. It wobbles worse at 4.0 m/s and steadies itself at
  4.6; the paper puts the change at 4.292.
- **Bends.** The rider steers left first to go right, without being told to. In a bend the lean is the one speed and radius ask for.
- **Brakes.** The hardest stop is limited by the back wheel lifting, as on a real one; on ice the tyres slide.
- **Power.** A measured rider needs 258.8 W on the level at 10.51 m/s (arXiv 2005.04229); this one needs 248.9 W.
- **Climbing.** Up 8 in 100 at 300 W the rider turns 70 a minute; seven professionals on the high passes of three-week races turned
  71.0, give or take 1.4 (Lucía and others, 2001).
- **Ability.** Eight men and eight women of each kind of training fall in the ratings of Allen and Coggan (2010) that go with it.
- **Muscles.** Thighs, calves and seat swell and thin as each leg goes round, by up to 6 mm. When the front and the back of the thigh pull is as
  da Silva and others (2016) measured it with wires in the muscle; the seat and the shin follow Pouliquen and others (2021).
- **Fit.** The knee is bent 31 degrees at the bottom of the turn; 25 to 35 is what fitters aim at.
- **Nothing passes through anything**, but for where weight presses: the saddle up to 27 mm into flesh that does not give yet, and the
  hoods up to 11 mm into the palms.

## Where the numbers come from

- Balance: Meijaard, Papadopoulos, Ruina and Schwab, *Linearized dynamics equations for the balance and steer of a bicycle*, 2007.
- `road_bike()`: usual lengths and angles for a racing bicycle sold as size 56, within a few millimetres of a 2026 geometry on bikeinsights.com. No maker's.
- `plain_bike()`: the table Reid Cycles prints for its Rapid in size L (reidcycles.com.au), with stack and reach from bikeinsights.com. No name or mark is drawn. The
  middle sprockets of its 14 to 28 freewheel, the stem and the width over the cranks are the usual ones, not published for it.
- Chain losses: Spicer's tests, 81 to 98.6 parts in 100 (ScienceDaily, 1999), and Wilson's table by way of djconnel.blogspot.com.
- Tyres: doi 10.1007/s11012-023-01684-z. Speed and power: arXiv 2005.04229.
- Sprints: PMC11027132 (1,523 W, 135 turns a minute, nothing left at 270) and Martin and others, 1998 (abstract only).
- Fit: PMC9219349 (knee 25 to 35 degrees). Cadence: Lucía and others, 2001, doi 10.1097/00005768-200108000-00018 (abstract only).
- Which muscles pull when: da Silva and others, 2016, doi 10.1007/s00421-016-3428-5; Pouliquen and others, 2021, doi 10.3389/fspor.2020.516911.
- Ratings of power: Allen and Coggan, *Training and Racing with a Power Meter*, 2010, as Garmin's manuals print them.
- Shares of a body's weight: de Leva, 1996.

**Assumed, not measured:** when the calf pulls, and how hard any muscle does; what each part weighs; the brakes' lever to pad; camber thrust; 0.2 kg m² for legs; how a push is shared
round the turn; how far the toes point; 3.6 mm between sprockets; 22 parts in 100 of breath turned into work; 65 to 84 parts in 100 of
the most breath held for an hour; 50 W for each kg of leg muscle in a sprint; the 7 degrees a bicycle is tipped under a standing rider.

## What it does not do yet

- Set off from standing still, put a foot down, or fall.
- Stand on the pedals in the physics. Standing is a pose, for pictures and for the files.
- Flesh does not flatten on the saddle, nothing on a rider jolts with the road, and cloth keeps the shape of the body.
- A rider sees no road: `power`, `curve` and `brakes` are wishes given from outside.
- Bumps, wet roads, a crosswind and punctures.
- `legs(...)` takes any numbers, for checking against published riders. Anything about somebody should come through `legs_of`.
