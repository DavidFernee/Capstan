# Proofs about Seachest's cryptography in the Capstan HOL kernel

**Status:** started. Layer 1 (`lib/hol/bits.cap`) is implemented and tested, layer 2
(`lib/hol/word32.cap`) has what the later layers have needed so far, layer 3 has the message
schedule and the compression function (`lib/hol/sha256_spec.cap`, `lib/hol/sha256_compress.cap`)
but not padding, and layer 4 has its first known-answer theorem, for one compression. No theorem
yet says anything about Seachest's own code.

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
   of a message. Done (`lib/hol/sha256_spec.cap`): the six functions, and the round
   constants and initial hash words as tables, each entry proved from the definition. Done
   (`lib/hol/sha256_compress.cap`): the message schedule `W256`, one round `ROUND256`, the 64
   rounds `ROUNDS256`, the compression function `COMPRESS256` and the initial hash value
   `IV256`. A block is a function from a word's index to the word, and the working variables
   are an 8-tuple. The schedule is built by recursion, one word at a time (`WSCHED`), and proved
   to be the standard's for every block: `t < 16 ==> W256 M t = M t`, and `n < 48 ==> W256 M
   (16 + n) = SSIG1 (W256 M (14 + n)) + W256 M (9 + n) + SSIG0 (W256 M (1 + n)) + W256 M n`
   (with `+` as `ADD32`), which is §6.2.2's `W_t` at `t = 16 + n`. The round and the
   compression are proved on explicit working variables: `ROUND256 k w (a, ..., h) =
   (T1 + T2, a, b, c, d + T1, e, f, g)`. To do: padding (§5.1.1), the split of a message into
   blocks, and the hash of a message as the compressions folded over its blocks.
4. **Known-answer theorems.** The FIPS 180-4 examples ("abc" and the two-block message)
   proved equal to their published digests, by evaluation in the kernel. Done
   (`lib/hol/sha256_compress.cap`, `lib/hol/sha256_kat_tests.cap`): `sha_schedule`,
   `sha_rounds` and `sha_compress` prove the schedule, the rounds and one compression of a
   block of numerals, by instantiating layer 3's theorems and evaluating the word operations;
   and for the one block of the padded "abc", `COMPRESS256 block IV256 = (ba7816bf, 8f01cfea,
   414140de, 5dae2223, b00361a3, 96177a9c, b410ff61, f20015ad)` is a theorem. The block is
   written out in the test, since padding is not yet a definition: the theorem is about the
   compression of that block, not yet about a hash of the three bytes. The schedule's first
   computed words and the first two rounds are also checked against the intermediate values
   NIST publishes with the example. To do: the two-block example, and both as theorems about
   the hash once layer 3 has padding. The word evaluators work by inference, with no numeral
   arithmetic (bar the sum in `ADD32`) and no rewriting beyond each bitwise operation's
   four-row truth table, which is proved once with the theory. `bitw_eval` instantiates
   `BITW`'s clause one bit at a time, reading `ODD` and `DIV 2` off the operands' outermost
   `BIT0` or `BIT1`, with `f` on two bits from the truth table. The shifts and the reduction
   modulo `2^32` use the proved
   `DIV x (EXP 2 (SUC n)) = DIV (DIV x 2) (EXP 2 n)`, `MOD x (EXP 2 (SUC n)) = MOD x 2 +
   2 * MOD (DIV x 2) (EXP 2 n)` and `x * EXP 2 (SUC n) = BIT0 (x * EXP 2 n)`. Each theorem
   used at every bit is kept with its quantifiers stripped and instantiated in one kernel step
   (`bits_inst`), rather than specialised a quantifier at a time: specialising (`spec`) makes
   a new copy of the definitions of `!` and `T` on every call, and the kernel's comparison of
   constants (`k_find` in `kernel.cap`) follows a chain of such copies that grows with each
   one, so evaluation that specialised at every bit slowed down as it went and one compression
   did not finish in forty minutes. Without it, the compression of a block takes about a
   minute of processor time. To do, in the kernel (its owner's
   file): keep those chains short. To do here if blocks need to be faster still: a proved
   byte-at-a-time split of `BITW`, `BITW (8 + k) f a b = BITW 8 f a b + 256 * BITW k f
   (a DIV 256) (b DIV 256)`, with each byte's result cached, and an adder by inference for
   `ADD32`'s sum.
5. **The implementation.** `lib/seachest/sha256.cap` related to the specification through the
   semantics of the Capstan subset (`lib/hol/cap_sem.cap`), once that semantics covers the
   list and bitwise operations the code uses.
6. **HMAC and PBKDF2** over the hash, specification first, then their known answers.

A Capstan bignum library, for the number theory that the ECC and lattice proofs will need,
is a separate piece of work.
