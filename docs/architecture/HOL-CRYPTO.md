# Proofs about Seachest's cryptography in the Capstan HOL kernel

**Status:** started. Layer 1 (`lib/hol/bits.cap`) is implemented and tested, layer 2
(`lib/hol/word32.cap`) is in progress, and the later layers are planned. No theorem yet says anything about Seachest's own code.

## Goal

Machine-checked theorems, in the Capstan HOL kernel ([HOL-KERNEL.md](HOL-KERNEL.md)), that
Seachest's primitives compute what their standards specify, starting with SHA-256
(FIPS 180-4), then HMAC (FIPS 198-1) and PBKDF2 (SP 800-132). The proofs are untrusted
libraries checked by the kernel, like the rest of `lib/hol/`.

## Layers

1. **Bits** (`lib/hol/bits.cap`, done). `ODD`, and `BITW k f a b`, which combines the low `k`
   bits of `a` and `b` with a boolean operation `f`, defined by primitive recursion on `k`.
   Proved: the numeral rules for `ODD` and `DIV _ 2`, the recursion clauses, and
   `BITW k f a b < 2^k`. `bitw_eval` proves `BITW k f a b = v` for numerals, one bit at a
   time, without the rewriter ever turning `SUC p` back into a numeral.
2. **32-bit words** (`lib/hol/word32.cap`). AND, OR, XOR and NOT as `BITW 32`; right shift
   as `DIV x (2^n)`; left shift as `(x * 2^n) MOD 2^32`; rotation as FIPS 180-4 §3.2 defines
   it, `(x >> n) OR (x << 32 - n)`; addition modulo `2^32`. Done: the bitwise operations, left
   shift, rotation and addition are below `2^32` for any arguments (right shift is not:
   `SHR 0 x` is `x`), and the operations evaluate on numerals, nested, with `<`, `DIV`, `MOD`
   and `-` on numerals proved along the way. To do, when the implementation proofs need them:
   the algebraic laws (XOR associative and commutative with 0 as identity, rotations compose).
3. **The SHA-256 specification** as HOL definitions, following FIPS 180-4 §4.1.2, §5 and §6.2:
   Ch, Maj, Σ0, Σ1, σ0 and σ1, the message schedule, one compression, padding and the hash
   of a message. Started (`lib/hol/sha256_spec.cap`): the six functions, and the round
   constants and initial hash words as tables, each entry proved from the definition. To do:
   the message schedule, the compression function, padding and the hash.
4. **Known-answer theorems.** The FIPS 180-4 examples ("abc" and the two-block message)
   proved equal to their published digests, by evaluation in the kernel. Done: the word
   evaluators work by inference, with no numeral arithmetic (bar the sum in `ADD32`) and no
   rewriting beyond each bitwise operation's four-row truth table. `bitw_eval` instantiates `BITW`'s clause one bit at a time, reading `ODD`
   and `DIV 2` off the operands' outermost `BIT0` or `BIT1`, with `f` on two bits from a
   four-row truth table. The shifts and the reduction modulo `2^32` use the proved
   `DIV x (EXP 2 (SUC n)) = DIV (DIV x 2) (EXP 2 n)`, `MOD x (EXP 2 (SUC n)) = MOD x 2 +
   2 * MOD (DIV x 2) (EXP 2 n)` and `x * EXP 2 (SUC n) = BIT0 (x * EXP 2 n)`. A 32-bit
   operation now takes about a tenth of a second rather than seconds. That is still several
   minutes a block, so to do: a proved byte-at-a-time split of `BITW`, `BITW (8 + k) f a b =
   BITW 8 f a b + 256 * BITW k f (a DIV 256) (b DIV 256)`, with each byte's result cached,
   and the same for the other operations.
5. **The implementation.** `lib/seachest/sha256.cap` related to the specification through the
   semantics of the Capstan subset (`lib/hol/cap_sem.cap`), once that semantics covers the
   list and bitwise operations the code uses.
6. **HMAC and PBKDF2** over the hash, specification first, then their known answers.

A Capstan bignum library, for the number theory that the ECC and lattice proofs will need,
is a separate piece of work.
