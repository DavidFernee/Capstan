# Keel cycle

A road bicycle that works, and people who ride it. Nothing about a ride is placed by hand: the chain pulls, the tyres grip, and the
rider balances, steers, picks gears, pedals and brakes. Everything is written in Capstan, with whole numbers only.

```
research/keel-cycle/check.sh             builds it all and measures it: about half an hour on four cores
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
| `lib/posture` | A frame in somebody's own size, and where their bones are on it: in the saddle, standing, on the drops, a hand or a foot off |
| `lib/saddled` | One of Keel's athletes on the bicycle, dressed, with hands closed round what they hold |
| `lib/drills` | What riders practise: faster and faster pedalling, one leg, a climb and a sprint out of the saddle, a bend, a hard stop, a drink, getting on and off |
| `lib/line` | Riders close behind one another, taking turns at the front |
| `lib/written` | A rider and a bicycle written to files, for a program that cannot hold this library: 48 poses round the pedals, and how each muscle swells in them and as they breathe in |

The riders are Keel's own people: bodies, faces and hands come from `keel-athletes`, so what gets better there gets better here. They wear
`keel-wardrobe`'s road shorts, jersey and shoes (`lib/road_wear`, `lib/road_shoe`), which anybody else can wear too; only the helmet and how a body fits a bicycle are
made in this folder. The bra, briefs and skin are left out where close clothes lie over them. The helmet's straps are laid over
each rider's own face: one before the ear, one behind it, a slider below the lobe and one under the jaw, drawn straight over hollows as webbing is. Two fingers of each hand
rest on the brake levers, and the levers swing on their pins as far as the brakes are on, the fingers with them. `touch_checks` asks whether a lever is inside a finger in two
ways: by counting how often a line goes through the hand's skin, and by how near the lever comes to the line of the finger's bones. The shortest riders' second finger does not quite reach.

`programs/ride` works out a ride and writes it down; `programs/film` draws it. They are two programs because one with the engine and
the people is past the compiler's limit on size. Every program with a whole person in it is near that limit too, so `check.sh` first leaves out
what it never uses, with `keel-athletes`' `whittle.py`. Nothing of a body is taken away to make room: the belly, back and veins are everybody's.

## Training

Riders are put through what cyclists practise, slowly enough to be looked at, because steady riding hides what is wrong. `drill_checks` watches the bones of
four people from 1,580 to 1,920 mm tall every 20 ms: no joint past where it stops, none faster than anybody's, no limb through the body or the bicycle.
`line_checks` rides five in a line for four minutes over a rise and through a gust. `drilled` draws a drill with all of somebody.

What that found, and what was mended:

- Everybody had a frame for somebody of 1,800 mm. A rider of 1,580 bent the ankles too far at every turn. Frames, cranks and bars now come in the rider's size.
- That also cured a standing rider's hand pressing 25 mm into the hoods; it is 11 now.
- Out of the saddle, the rocking bicycle took the bars 6 mm past what a longer trunk's arms reach, and a finger went into the brake lever. Riders now lean until the farther
  arm is still bent 12 degrees; `able_checks` asks it of 24 bodies.
- A leg swung out behind had its knee bending the wrong way. A knee off the pedals now goes round with its leg.
- Drinking, nothing drew the bottle once it was out of its cage. It is in the hand now, spout to the mouth.
- Riders who watched only the gap ran into the wheel ahead when a hill began. They now also see whether the one ahead is slowing, and the nearest they come is 201 mm.

In the line the second gives 69 parts in 100 of what the first does, the third 61 and the fourth 60; a pursuit team on a track measured 71, 64 and 64 (Broker and others, 1999).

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
- Behind another rider: Barry and others, 2015, doi 10.1007/s12283-015-0172-8 (45, 55 and 57 parts in 100 less drag in second, third and fourth place); Spoelstra and others, 2021,
  doi 10.1016/j.jweia.2021.104797 (abstract only: 27 to 66 less on the road, 0.32 to 0.85 m behind); Broker, Kyle and Burke, 1999, doi 10.1097/00005768-199911000-00026 (abstract, by way of PubMed).
- Ratings of power: Allen and Coggan, *Training and Racing with a Power Meter*, 2010, as Garmin's manuals print them.
- Shares of a body's weight: de Leva, 1996.

**Assumed, not measured:** when the calf pulls, and how hard any muscle does; what each part weighs; the brakes' lever to pad; camber thrust; 0.2 kg m² for legs; how a push is shared
round the turn; how far the toes point; 3.6 mm between sprockets; 22 parts in 100 of breath turned into work; 65 to 84 parts in 100 of
the most breath held for an hour; 50 W for each kg of leg muscle in a sprint; the 7 degrees a bicycle is tipped under a standing rider;
how a frame changes with its rider's height; how the draught fades with the gap; how soon a rider answers the wheel ahead; how somebody gets on and off, and when, which is judged from watching riders.

## What it does not do yet

- Set off from standing still, put a foot down, or fall, on the engine. Getting on and off is a drill worked out by hand, with nothing to say whether the rider would keep their balance.
- Stand on the pedals in the physics. Standing is a pose, for pictures and for the files.
- Flesh does not flatten on the saddle, nothing on a rider jolts with the road, and cloth keeps the shape of the body.
- A rider sees no road: `power`, `curve` and `brakes` are wishes given from outside.
- Bumps, wet roads, a crosswind and punctures.
- `legs(...)` takes any numbers, for checking against published riders. Anything about somebody should come through `legs_of`.
