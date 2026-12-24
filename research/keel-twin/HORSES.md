# Horses

**Status:** experimental prototype, on #1224. Riderless. Not veterinary, and no vet has seen it.

![A Waler's head, neck and mane](images/waler-head.jpg)

A horse is made by saying what breed it is, how old, and how big:

```
match(horse(Breed.Waler, years(7), hands(15,2))) {
    case Foaled(h)    { h.coated(0);  Bones b = h.posed(h.gaits(millimetres_a_second(11000)), phase); }
    case Refused(why) { println(why); }       // "a Shetland pony of 16.0 hands is outside the breed: 7.0 hands to 11.2 hands"
}
```

- **Breed:** Waler, Thoroughbred, Arabian, StockHorse, QuarterHorse, Clydesdale, Percheron, Shetland.
- **Age:** `years(n)` or `months(n)`, from birth to 45 years.
- **Size:** height at the withers *when grown*. A foal is given the size it will be, and stands as high as a foal of that age does.

These change the animal, not its scale: a foal is long in the leg and short in the neck; a draught horse has bone and feather; an old horse's back sinks and its face greys.

## Libraries

| File | What it does |
|---|---|
| `animal/breed` | Breeds with published heights and weights, growth by age, coats |
| `animal/horse` | The constructor; a skeleton of four jointed legs, back, neck and head, posed for any stride |
| `animal/gait` | Walk, trot, canter and gallop: which foot is down, and when, at any speed |
| `animal/flesh` | Muscles as shapes that melt together, and the skin laid over them |
| `animal/body` | The muscles, head, eyes, hooves, coat colours, mane and tail of a horse |
| `animal/hair` | The lie of a coat, single hairs along it, and their shine |
| `animal/tape` | Measures a horse with stick and tape, from what is drawn |
| `animal/mob` | Many horses together, and the dust from each foot as it strikes |
| `render/land` | The quick renderer on dry ground |

**For riders:** `Mob.seats` gives, for every horse and frame, where the saddle, both stirrup irons and the bit are, and how far the back is tipped.

## Proportions

![A Waler, and a foal of two months](images/waler-side.jpg)

The skeleton is built from surveys in which living horses were marked at bony landmarks, and the drawn horse is measured at the same landmarks (`programs/horse_marks.cap`). Lengths and girths are hundredths of the height at the withers.

| Landmark | Surveys | Waler | Thoroughbred | Arabian |
|---|---|---|---|---|
| withers to point of shoulder | 37.4 ± 1.8 | 39.0 | 39.0 | 38.9 |
| shoulder to elbow (humerus) | 17.8 ± 1.6 | 17.8 | 17.8 | 17.7 |
| elbow to mid-knee (radius) | 27.8 ± 1.8 | 27.5 | 27.5 | 27.5 |
| mid-knee to fetlock (fore cannon) | 18.1 ± 1.2 | 17.9 | 17.9 | 17.9 |
| fore fetlock above the ground | 11.0 ± 0.7 | 10.9 | 10.9 | 10.9 |
| hip to stifle (femur) | 29.7 ± 2.3 | 28.2 | 28.3 | 28.2 |
| stifle to mid-hock (tibia) | 33.0 ± 2.6 | 31.1 | 31.2 | 31.1 |
| mid-hock to fetlock (hind cannon) | 22.2 ± 1.7 | 21.8 | 21.9 | 22.0 |
| hind fetlock above the ground | 11.2 ± 0.8 | 11.1 | 11.2 | 11.3 |
| elbow above the ground | 56.8 ± 2.0 | 56.4 | 56.4 | 56.5 |
| breastbone above the ground | 53.1 ± 2.0 | 53.0 | 53.1 | 53.1 |
| withers to breastbone | 46.3 ± 1.8 | 46.9 | 46.8 | 46.8 |
| croup above the ground | 99.8 ± 2.0 | 101.1 | 101.2 | 101.1 |
| withers to croup | 49.6 ± 3.0 | 48.3 | 48.3 | 48.0 |
| croup to flank | 35.0 ± 2.5 | 36.8 | 36.8 | 37.0 |
| point of shoulder to buttock | 100.0 ± 3.0 | 101.7 | 101.7 | 101.2 |
| round the girth | 115.5 ± 4.0 | 118.7 | 118.3 | 118.6 |
| round the middle of the neck | 62.1 ± 4.0 | 64.2 | 64.0 | 64.7 |
| head, poll to lips | 39.2 ± 2.0 | 39.2 | 38.9 | 37.9 |
| head, across the brows | 14.4 ± 1.2 | 14.2 | 14.2 | 13.8 |
| across the points of shoulder | 27.2 ± 1.8 | 27.4 | 27.3 | 27.4 |
| across the hips | 33.3 ± 2.0 | 32.2 | 32.1 | 32.1 |
| round the forearm | 26.2 ± 2.2 | 26.1 | 26.1 | 26.1 |
| round the knee | 20.6 ± 1.2 | 20.6 | 20.3 | 20.5 |
| round the cannon | 12.4 ± 0.8 | 12.2 | 12.0 | 12.0 |
| round the fetlock | 17.3 ± 1.2 | 16.7 | 16.4 | 16.6 |
| slope of the shoulder | 56° ± 4° | 52° | 52° | 52° |
| shoulder joint | 102° ± 5° | 97° | 97° | 97° |
| elbow joint | 141° ± 6° | 136° | 136° | 136° |
| knee | 180° ± 3° | 180° | 180° | 180° |
| hip joint | 94° ± 8° | 90° | 90° | 90° |
| stifle joint | 125° ± 6° | 123° | 123° | 122° |
| hock joint | 145° ± 4° | 144° | 144° | 144° |

The range is about one standard deviation of the animals measured, or the spread between surveys where several are used. **This is agreement with the average horse, not with a particular one.** The model was adjusted until it agreed, so it is a fit and not a prediction.

- **No survey of Walers was found.** The Waler is built as a riding horse of Thoroughbred and Arabian proportions, with slightly more bone. That is a supposition.
- **Quarter Horses, draught horses and Shetlands** have no bone survey here. They are held to published weight, and draught horses to surveyed girth, length and neck.
- The femur, tibia and hips sit towards the small side of their ranges, and the shoulder is a little more laid back than the average.
- One survey gives the elbow as 115 degrees. Two others give 138 and 145, from different landmarks, and are used.
- In a newborn, the humerus, radius, femur, tibia and both cannons are within 10% of measured foals for their height. The humerus was corrected to those foals; the others were not.

## Size and weight

| | Age | Stands | Girth, cm | Length, cm | Weight, kg | Published, kg |
|---|---|---|---|---|---|---|
| Waler | 8 years | 15.2 hands | 187 | 160 | 462 | 500 |
| Thoroughbred | 8 years | 16.0 hands | 193 | 166 | 507 | 500 |
| Arabian | 8 years | 14.2 hands | 175 | 149 | 379 | 425 |
| Australian Stock Horse | 8 years | 15.1 hands | 184 | 158 | 440 | 480 |
| Quarter Horse | 8 years | 15.0 hands | 184 | 159 | 443 | 488 |
| Clydesdale | 8 years | 17.2 hands | 225 | 187 | 828 | 851 |
| Percheron | 8 years | 17.2 hands | 227 | 190 | 845 | 851 |
| Shetland pony | 8 years | 10.1 hands | 142 | 124 | 199 | 190 |
| Waler | 0 months | 9.3 hands | 91 | 77 | 57 | 50 |
| Waler | 3 months | 11.2 hands | 123 | 94 | 121 | 140 |
| Waler | 6 months | 12.3 hands | 144 | 111 | 193 | 220 |
| Waler | 12 months | 14.0 hands | 162 | 129 | 281 | 315 |
| Waler | 2 years | 15.0 hands | 181 | 148 | 398 | 445 |
| Waler | 20 years | 15.2 hands | 187 | 160 | 457 | 500 |
| Waler | 30 years | 15.2 hands | 187 | 159 | 448 | 500 |

*Published* is the breed's weight, scaled by the cube of height and by age. Those for the Waler and the Stock Horse are supposed. The Arabian comes out 11% light, the Quarter Horse 9%, and foals of three months 14%. By the weigh-tape rule, the surveyed Arabians' own girth and length also give 392 kg, against 425 weighed.

## Checks

`programs/horse_checks.cap`: 59 pass. They cover the landmarks above, size, growth, refusals and gait. At the trot, canter and gallop a grown horse's planted foot moves 1 mm at most; at the walk, 9 mm. Before the skeleton was corrected it was 17 mm at the gallop.

They also found a fault in `render/light.cap` from #1222: `Roots.of` gave sixteen times the square root of any number under 256. It is corrected here. The ship and aircraft pictures were not redrawn.

## The line at Beersheba

![Riderless Walers in line at the gallop](images/waler-line.jpg)

`programs/horse_line.cap` draws riderless Walers in line.

| | |
|---|---|
| Five yards from horse to horse | historynet.com; City of Parramatta says 5 metres |
| Three lines, 300 yards apart; about 800 men | historynet.com. Not drawn yet: one line only |
| 4.30 pm, 31 October 1917 | 12th Light Horse Regiment's report, Australian War Memorial |
| Sun 4 degrees up, bearing 251 | Worked out for 31.24 N 34.79 E, taking clocks as two hours ahead of Greenwich |
| Riding north-west | The attack came from the south-east (Australian War Memorial) |
| 11 m/s | Supposed. No recorded speed was found |
| Bare level ground, thin cloud | Supposed |

## Known faults

- Muscles, and the shape of the skin between landmarks, are from general knowledge and by eye.
- Horses do not see or avoid one another, change pace, lean, stumble or tire. The ground is level.
- The mane streams by rule, not by the wind.
- Ears, lips and the inside of the nostril are simple. There are no veins or wrinkles.
- The dust is made to look right and is not calculated.
- A portrait takes about 14 seconds on one core; a frame of six horses about 20. Far too slow for 800.
- Native x86-64 only. The C back end and the repository's full suite were not run.

## Sources

Read on 24 December 2026, some through search extracts and page summaries.

- Strides a second: Minetti and others, *J. Exp. Biol.* 202 (1999) 2329. Feet at the gallop: Witte and others, *J. Exp. Biol.* 209 (2006) 4389.
- Growth: ker.com (Kentucky Equine Research) and horses.extension.org. Height at birth is supposed.
- Girth, length and weight of 62 Arabians and 138 draught horses: extension.umn.edu.
- Bone lengths, joint angles, body: 50 Arabian and 50 Thoroughbred racehorses, dergipark.org.tr article 3277545.
- Elbow and breastbone heights, widths, girths of the leg: 17 sport horses, *R. Bras. Zootec.*, scielo.br. Leg girths: 168 Arabians, revistas.usp.br/bjvras article 223460.
- Bodies and heads: 48 horses, *Arch. Anim. Breed.* 68 (2025) 253. Bones: 35 horses, PMC4019204.
- Foals: warmbloods at one week, Virginia Tech thesis, vtechworks.lib.vt.edu.
- Breed heights and weights: beside each breed in `lib/animal/breed.cap`.
- Hair: Cabral and Leedom (1993); Kajiya and Kay (1989).
