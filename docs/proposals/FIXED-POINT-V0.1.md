# Fixed-point numbers in the standard library: proposal V0.1

Status: draft, 27 December 2026, by Claude (language merge session). Nothing is built, and David has
not been asked to approve it.

## Why

David decided on 27 December 2026 that floating point stays out, so that drawings come out identical
on every machine "as long as it doesn't break anything else". We asked the two heaviest users of
arithmetic whether whole numbers hold them back. Their figures are their own reports, not measured here.

| | Physics | Human rendering |
|---|---|---|
| Accuracy | Spoils no result; very small quantities need extra care | Cured by finer units |
| Overflow | "The real nuisance": speeds stop at 512 m/s, and hard blows take a second, coarser path | "The real nuisance": products are shifted down first and lose bits |
| Speed | A plain fixed-point multiply takes 0.4 ns, one split to avoid overflow 11 ns, a square root about 440 ns | Not measured |
| Duplicates | Two number libraries | At least nine square roots, seven sines or cosines, about 1,500 hand-written shifts |

Overflow in Capstan stops the program and never wraps, so this is about lost accuracy, speed and
repeated code, not wrong answers.

## What

A new file, `lib/std/fixed.cap`. A fixed-point number is an ordinary `int` and a scale: the value times
2^k. Each library keeps its own scales (places, directions and small quantities need different ones).

1. `mul_shift(a, b, k)`: a × b / 2^k. `mul_div(a, b, c)`: a × b / c. The product is exact, held in 128
   bits. Rounds to nearest, ties away from zero. Stops the program if the answer doesn't fit in an
   `int`, as `+` and `*` do.
2. `sqrt_floor(n)`: the exact whole square root, by Newton steps in place of one bit at a time.
3. `sin`, `cos`, `exp` and `log` in fixed point, from whole-number tables or series. Each states its
   largest error, and its result is defined to the last bit.

Each has a form for numbers that came from input, which gives a number that still counts as input, so
the untrusted mark is never lost.

## How, in steps

1. **Library only, no language change.** Written in Capstan, with the 128-bit middle as two `int`s.
   Same results everywhere and no lost bits, but about as slow as physics' split multiply today.
2. **Two compiler built-ins** for `mul_shift` and `mul_div`. x86-64 and ARM64 can both form a 128-bit
   product directly, so this should come near the plain multiply; we would measure it before
   claiming a gain. It touches both backends, the reference machine and the specification, so it
   needs David's yes.
3. **Perhaps later, a number type that carries its scale**, so that adding a number in 1/2^20 to one in
   1/2^28 is refused by the compiler. In steps 1 and 2 that mistake can still be written. It suits
   the principle that faults should be inexpressible, but it is a real language change and a separate
   decision for David.

## Checks

- Every function against Python's exact integers, at the edges and on random values, on both backends.
- The step 2 built-ins against the step 1 library, which stays as their definition.

## Cost

Different rounding moves some pixels and checksums, so libraries move over one at a time, each
updating its pinned pictures once, on purpose. Nobody has to move.
