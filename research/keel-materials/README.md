# Keel materials

How materials behave: what is known of each, where each number came from, and what is not known. Capstan only: no C, no JavaScript, no outside library. Whole numbers throughout, so the same input gives the same answer to the last bit. How surfaces *look* is separate, in [`research/keel-k7/lib/materials`](../keel-k7/lib/materials/materials.cap); a material here only names its look.

```
research/keel-materials/check.sh        # after `make native`
```

## Stage 1: the record (`lib/record.cap`)

```java
if (let e = jarrah.known(WET, STIFFNESS)) { ... } else { ... }     // MPa; the compiler makes you say what to do if it is missing
jarrah.figure(WET, STIFFNESS).source()                              // who says so, or "ASSUMED: why"
jarrah.sheet()                                                      // every figure, unit, range and source, then what is missing
```

- **Twenty properties**, each with one fixed unit: density; stiffness; strength in tension, compression, shear and bending; hardness; toughness; stretch at breaking; thermal expansion and conductivity; and, for ground, friction angle and cohesion.
- **A missing figure is `none`, never nought.** A figure is sealed: a program cannot read it without meeting the case where it is missing.
- **Along and across the grain, dry and wet, loose and packed** are kept apart. Timber never answers for one with the other. Metal, stone, glass and rubber are taken as the same wet as dry, which is not true of porous stone and brick.
- **Every figure says where it came from.** One with no source, below nought, over 1,000,000 or outside its own range is refused: it reads as missing and says why.

`known()` allocates a little, so it is for setting up and not for a physics step.

[Keel's Acceptable Use Policy](../keel-k7/ACCEPTABLE-USE.md) applies. No armour, projectiles, fragments, explosives or blast, and no human or animal tissue, belong here.
