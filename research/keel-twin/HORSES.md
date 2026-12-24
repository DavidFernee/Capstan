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

## Drawn against published

Measured from the drawn shape. The proportions behind it were set by eye and adjusted until girth, length and weight came near these figures, so this shows a good fit and not a prediction.

| | Age | Stands | Girth, cm | Length, cm | Weight, kg | Published, kg |
|---|---|---|---|---|---|---|
| Waler | 8 years | 15.2 hands | 190 | 164 | 481 | 500 |
| Thoroughbred | 8 years | 16.0 hands | 182 | 162 | 445 | 500 |
| Arabian | 8 years | 14.2 hands | 177 | 152 | 382 | 425 |
| Australian Stock Horse | 8 years | 15.1 hands | 188 | 163 | 468 | 480 |
| Quarter Horse | 8 years | 15.0 hands | 192 | 169 | 503 | 488 |
| Clydesdale | 8 years | 17.2 hands | 226 | 190 | 829 | 851 |
| Percheron | 8 years | 17.2 hands | 232 | 196 | 883 | 851 |
| Shetland pony | 8 years | 10.1 hands | 144 | 125 | 205 | 190 |
| Waler | 0 months | 9.2 hands | 84 | 71 | 47 | 50 |
| Waler | 3 months | 11.1 hands | 116 | 93 | 109 | 140 |
| Waler | 6 months | 12.3 hands | 142 | 115 | 194 | 220 |
| Waler | 12 months | 14.0 hands | 161 | 132 | 282 | 315 |
| Waler | 2 years | 15.0 hands | 181 | 152 | 402 | 445 |
| Waler | 20 years | 15.2 hands | 190 | 163 | 473 | 500 |
| Waler | 30 years | 15.2 hands | 189 | 162 | 463 | 500 |

Surveys: Arabians, girth 178 and length 147; draught horses, 226 and 188. Young foals come out light: 22% at three months.

*Published* is the breed's weight, scaled by the cube of height and by age. Those for the Waler and the Stock Horse are supposed. The lightest fit is the Thoroughbred, 11% under.

## Checks

`programs/horse_checks.cap`: 48 pass. They cover size, growth, refusals and gait. For seven combinations of horse and speed, a planted foot stays within 2.5% of the horse's height of where it was put. That tolerance was fixed first; three checks failed and the way the body is carried was corrected.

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

- Anatomy is from general knowledge and by eye.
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
- Breed heights and weights: beside each breed in `lib/animal/breed.cap`.
- Hair: Cabral and Leedom (1993); Kajiya and Kay (1989).
